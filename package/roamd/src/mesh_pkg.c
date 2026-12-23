#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>

#include <libubox/blobmsg_json.h>
#include <libubox/uclient.h>

#include "roamd.h"
#include "mesh.h"

const char *const mesh_pkg_names[MESH_PKG_COUNT] = {
	MESH_PKG_MAIN,
	MESH_PKG_UI,
	MESH_PKG_I18N
};

#define PKG_CERT	"/etc/roamd/pkg.crt"
#define SYS_CERTS	"/etc/ssl/certs/ca-certificates.crt"
#define PKG_DIR		"/var/run/roamd/pkg"
#define PKG_TIMEOUT	20000
#define SYNC_WAIT_STEP	500
#define SYNC_WAIT_MAX	300000
#define PKG_INDEX_MAX	1048576
#define PKG_CACHE_TTL	300000
#define PKG_REDIRECT_MAX	5

struct pkg_fetch {
	struct uloop_timeout finish;
	struct uclient *cl;
	struct ustream_ssl_ctx *ssl;
	const struct ustream_ssl_ops *ops;
	char *buf;
	size_t len;
	FILE *out;
	unsigned int redirects;
	bool ok;
	bool failed;
	mesh_pkg_cb cb;
	void *priv;
};

struct pkg_cache {
	char branch[MESH_WORD_MAX];
	char arch[MESH_ARCH_MAX];
	char name[MESH_NAME_MAX];
	struct mesh_pkg_meta meta;
	uint64_t taken;
	bool valid;
	unsigned int busy;
};

static struct pkg_cache cache[16];

static bool pkg_url(char *out, size_t len)
{
	if (!mesh.pkg_url[0])
		return false;

	if (strncmp(mesh.pkg_url, "https://", 8))
		return false;

	snprintf(out, len, "%s", mesh.pkg_url);

	return true;
}

bool mesh_pkg_feed_url(const char *branch, const char *arch, char *out, size_t len)
{
	char tmpl[MESH_URL_MAX];
	const char *p;
	size_t used = 0;

	if (!len || !pkg_url(tmpl, sizeof(tmpl)))
		return false;

	if (!strstr(tmpl, "%b") && !strstr(tmpl, "%a")) {
		int written = snprintf(out, len, "%s/%s/%s", tmpl, branch, arch);

		return written >= 0 && (size_t)written < len;
	}

	for (p = tmpl; *p; p++) {
		const char *sub = NULL;
		size_t n;

		if (p[0] == '%' && p[1] == 'b')
			sub = branch;
		else if (p[0] == '%' && p[1] == 'a')
			sub = arch;

		if (!sub) {
			if (used + 1 >= len)
				return false;
			out[used++] = *p;
			continue;
		}

		n = strlen(sub);
		if (n >= len - used)
			return false;
		memcpy(out + used, sub, n);
		used += n;
		p++;
	}

	out[used] = 0;

	return true;
}

static void fetch_free(struct pkg_fetch *f)
{
	uloop_timeout_cancel(&f->finish);
	if (f->cl)
		uclient_free(f->cl);

	if (f->ssl && f->ops)
		f->ops->context_free(f->ssl);

	if (f->out)
		fclose(f->out);

	free(f->buf);
	free(f);
}

static void finish_cb(struct uloop_timeout *t)
{
	struct pkg_fetch *f = container_of(t, struct pkg_fetch, finish);
	mesh_pkg_cb cb = f->cb;
	void *priv = f->priv;
	bool ok = f->ok;
	char *buf = f->buf;
	size_t len = f->len;

	f->buf = NULL;

	if (f->cl)
		uclient_free(f->cl);
	if (f->ssl && f->ops)
		f->ops->context_free(f->ssl);
	if (f->out)
		fclose(f->out);

	free(f);

	if (cb)
		cb(priv, ok, buf, len);

	free(buf);
}

static void fetch_done(struct pkg_fetch *f, bool ok)
{
	if (!ok)
		f->failed = true;
	f->ok = ok && !f->failed;
	uloop_timeout_set(&f->finish, 0);
}

static void read_cb(struct uclient *cl)
{
	struct pkg_fetch *f = cl->priv;
	char buf[4096];
	int len;

	while (!f->failed && (len = uclient_read(cl, buf, sizeof(buf))) > 0) {
		char *grown;

		if (f->out) {
			if (f->len + (size_t)len > 16 * PKG_INDEX_MAX) {
				fetch_done(f, false);
				return;
			}
			if (fwrite(buf, 1, len, f->out) != (size_t)len) {
				fetch_done(f, false);
				return;
			}

			f->len += len;
			continue;
		}

		if (f->len + len + 1 > PKG_INDEX_MAX) {
			fetch_done(f, false);
			return;
		}

		grown = realloc(f->buf, f->len + len + 1);
		if (!grown) {
			fetch_done(f, false);
			return;
		}
		f->buf = grown;

		memcpy(f->buf + f->len, buf, len);
		f->len += len;
		f->buf[f->len] = 0;
	}
}

static bool pkg_redirect_ok(const char *location)
{
	/* Relative redirects keep the verified HTTPS origin in libuclient. */
	return location && location[0] &&
	       (!strncmp(location, "https://", 8) || !strchr(location, ':'));
}

static void header_done_cb(struct uclient *cl)
{
	struct pkg_fetch *f = cl->priv;
	static const struct blobmsg_policy policy = {
		.name = "location",
		.type = BLOBMSG_TYPE_STRING,
	};
	struct blob_attr *location = NULL;

	if (cl->status_code != 301 && cl->status_code != 302 && cl->status_code != 303 &&
	    cl->status_code != 307 && cl->status_code != 308)
		return;

	if (f->redirects >= PKG_REDIRECT_MAX || !cl->meta)
		goto fail;

	blobmsg_parse(&policy, 1, &location, blob_data(cl->meta), blob_len(cl->meta));
	if (!location || !pkg_redirect_ok(blobmsg_get_string(location)))
		goto fail;

	f->redirects++;
	if (uclient_http_redirect(cl) > 0)
		return;

fail:
	fetch_done(f, false);
}

static void eof_cb(struct uclient *cl)
{
	struct pkg_fetch *f = cl->priv;

	fetch_done(f, cl->status_code == 200);
}

static void error_cb(struct uclient *cl, int code)
{
	roam_log(ROAM_L_DEBUG, "mesh: repository request failed: %s", uclient_strerror(code));
	fetch_done(cl->priv, false);
}

static const struct uclient_cb fetch_cb = {
	.data_read = read_cb,
	.data_eof = eof_cb,
	.header_done = header_done_cb,
	.error = error_cb,
};

static bool fetch_add_ca(struct pkg_fetch *f, const char *path)
{
	if (access(path, R_OK))
		return false;

	return f->ops->context_add_ca_crt_file(f->ssl, path) == 0;
}

bool mesh_pkg_get(const char *url, const char *path, mesh_pkg_cb cb, void *priv)
{
	struct pkg_fetch *f;
	bool verify;

	if (!url || strncmp(url, "https://", 8))
		return false;

	f = calloc(1, sizeof(*f));
	if (!f)
		return false;

	f->cb = cb;
	f->priv = priv;
	f->finish.cb = finish_cb;

	if (path) {
		f->out = fopen(path, "w");
		if (!f->out)
			goto fail;
	}

	f->ssl = mesh_ssl_context(&f->ops);
	if (!f->ssl)
		goto fail;

	verify = fetch_add_ca(f, SYS_CERTS);

	if (fetch_add_ca(f, PKG_CERT))
		verify = true;
	if (!verify) {
		roam_log(ROAM_L_ERR, "mesh: no trusted CA for package repository");
		goto fail;
	}

	f->cl = uclient_new(url, NULL, &fetch_cb);
	if (!f->cl)
		goto fail;

	f->cl->priv = f;
	uclient_http_set_ssl_ctx(f->cl, f->ops, f->ssl, true);
	uclient_set_timeout(f->cl, PKG_TIMEOUT);

	if (uclient_connect(f->cl) || uclient_http_set_request_type(f->cl, "GET") ||
	    uclient_request(f->cl))
		goto fail;

	return true;

fail:
	f->cb = NULL;
	fetch_free(f);

	return false;
}

static struct pkg_cache *cache_find(const char *branch, const char *arch, const char *name)
{
	unsigned int i;

	for (i = 0; i < ARRAY_SIZE(cache); i++) {
		struct pkg_cache *c = &cache[i];

		if (!strcmp(c->branch, branch) && !strcmp(c->arch, arch) && !strcmp(c->name, name))
			return c;
	}

	return NULL;
}

static struct pkg_cache *cache_take(const char *branch, const char *arch, const char *name)
{
	struct pkg_cache *c = cache_find(branch, arch, name), *victim = NULL;
	unsigned int i;

	if (c)
		return c->busy ? NULL : c;

	for (i = 0; i < ARRAY_SIZE(cache); i++) {
		c = &cache[i];

		if (c->busy)
			continue;

		if (!c->branch[0]) {
			victim = c;
			break;
		}

		if (!victim || c->taken < victim->taken)
			victim = c;
	}

	if (!victim)
		return NULL;

	memset(victim, 0, sizeof(*victim));
	snprintf(victim->branch, sizeof(victim->branch), "%s", branch);
	snprintf(victim->arch, sizeof(victim->arch), "%s", arch);
	snprintf(victim->name, sizeof(victim->name), "%s", name);

	return victim;
}

static bool opkg_meta(const char *index, const char *name, struct mesh_pkg_meta *out)
{
	const char *line = index;
	bool in_pkg = false;

	memset(out, 0, sizeof(*out));

	while (line && *line) {
		const char *end = strchr(line, '\n');
		size_t len = end ? (size_t)(end - line) : strlen(line);
		char buf[256];

		snprintf(buf, sizeof(buf), "%.*s", (int)(len < sizeof(buf) ? len : sizeof(buf) - 1),
			 line);

		if (!strncmp(buf, "Package: ", 9))
			in_pkg = !strcmp(buf + 9, name);
		else if (!buf[0])
			in_pkg = false;
		else if (in_pkg && !strncmp(buf, "Version: ", 9))
			snprintf(out->version, sizeof(out->version), "%.*s",
				 (int)sizeof(out->version) - 1, buf + 9);
		else if (in_pkg && !strncmp(buf, "Filename: ", 10))
			snprintf(out->file, sizeof(out->file), "%.*s",
				 (int)sizeof(out->file) - 1, buf + 10);
		else if (in_pkg && !strncmp(buf, "SHA256sum: ", 11))
			snprintf(out->sum, sizeof(out->sum), "%.*s",
				 (int)sizeof(out->sum) - 1, buf + 11);

		line = end ? end + 1 : NULL;
	}

	return strlen(out->file) > strlen(name) + 4 &&
	       !strncmp(out->file, name, strlen(name)) &&
	       (out->file[strlen(name)] == '-' || out->file[strlen(name)] == '_') &&
	       out->version[0] &&
	       strspn(out->file, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._+-~") == strlen(out->file) &&
	       strspn(out->version, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._+-~") == strlen(out->version) &&
	       strlen(out->sum) == 64 &&
	       strspn(out->sum, "0123456789abcdefABCDEF") == 64 &&
	       (strstr(out->file, ".apk") == out->file + strlen(out->file) - 4 ||
	        strstr(out->file, ".ipk") == out->file + strlen(out->file) - 4);
}

/* A signed, common text manifest covers complete APK/IPK bytes. This
 * also permits a controller using opkg to verify APKs for newer nodes. */
struct index_job {
	struct pkg_cache *slot;
	char url[MESH_URL_MAX];
	char name[MESH_NAME_MAX];
	char index[64];
	char signature[64];
	mesh_pkg_ready cb;
	void *priv;
};

static void index_done(struct index_job *job, bool ok)
{
	mesh_pkg_ready cb = job->cb;
	void *priv = job->priv;

	if (job->index[0])
		unlink(job->index);
	if (job->signature[0])
		unlink(job->signature);
	job->slot->valid = ok;
	job->slot->taken = roam_now;
	job->slot->busy--;
	free(job);

	if (cb)
		cb(priv, ok);
}

static bool index_temp(char *path, size_t len)
{
	int fd;

	snprintf(path, len, "/tmp/roamd-index.XXXXXX");
	fd = mkstemp(path);
	if (fd < 0) {
		path[0] = 0;
		return false;
	}
	close(fd);
	return true;
}

static void signature_ready(void *priv, bool ok, char *data, size_t len)
{
	struct index_job *job = priv;
	char *manifest = NULL;
	char *argv[] = { "/usr/bin/usign", "-V", "-m", job->index, "-x", job->signature,
			 "-p", ROAMD_MANIFEST_KEY, NULL };

	(void)data;
	(void)len;
	if (ok)
		ok = mesh_run(argv, -1, NULL, 0, 5000) == 0;
	if (ok) {
		manifest = mesh_slurp(job->index, PKG_INDEX_MAX);
		ok = manifest && opkg_meta(manifest, job->name, &job->slot->meta);
	}
	free(manifest);
	index_done(job, ok);
}

static void packages_ready(void *priv, bool ok, char *data, size_t len)
{
	struct index_job *job = priv;
	char url[MESH_URL_MAX + 16];

	(void)data;
	if (!ok || !len) {
		index_done(job, false);
		return;
	}
	snprintf(url, sizeof(url), "%s/Packages.sig", job->url);
	if (!mesh_pkg_get(url, job->signature, signature_ready, job))
		index_done(job, false);
}

bool mesh_pkg_refresh(const char *branch, const char *arch, const char *name,
		      mesh_pkg_ready cb, void *priv)
{
	struct index_job *job;
	char url[MESH_URL_MAX + 16];

	job = calloc(1, sizeof(*job));
	if (!job)
		return false;
	job->slot = cache_take(branch, arch, name);
	if (!job->slot) {
		free(job);
		return false;
	}
	job->cb = cb;
	job->priv = priv;
	snprintf(job->name, sizeof(job->name), "%s", name);
	if (!mesh_pkg_feed_url(branch, arch, job->url, sizeof(job->url))) {
		free(job);
		return false;
	}
	job->slot->busy++;
	if (!index_temp(job->index, sizeof(job->index)) ||
	    !index_temp(job->signature, sizeof(job->signature))) {
		/* Do not invoke the callback when setup fails synchronously. */
		job->cb = NULL;
		index_done(job, false);
		return false;
	}
	snprintf(url, sizeof(url), "%s/Packages", job->url);
	if (!mesh_pkg_get(url, job->index, packages_ready, job)) {
		job->cb = NULL;
		index_done(job, false);
		return false;
	}
	return true;
}

bool mesh_pkg_known(const char *branch, const char *arch, const char *name,
		    struct mesh_pkg_meta *out)
{
	const struct pkg_cache *c = cache_find(branch, arch, name);

	if (!c || !c->valid)
		return false;

	if (out)
		*out = c->meta;

	return true;
}

bool mesh_pkg_stale(const char *branch, const char *arch, const char *name)
{
	const struct pkg_cache *c = cache_find(branch, arch, name);

	if (!c)
		return true;

	return !c->busy && (!c->taken || roam_now - c->taken > PKG_CACHE_TTL);
}

static bool pkg_digest_ok(const char *path, const struct mesh_pkg_meta *meta)
{
	char hex[65];

	if (!roam_sha256_file(path, hex, sizeof(hex))) {
		return false;
	}

	return !strcasecmp(hex, meta->sum);
}

bool mesh_pkg_path(const char *branch, const char *arch, const char *name,
		   char *out, size_t len)
{
	struct mesh_pkg_meta meta;

	if (!mesh_pkg_known(branch, arch, name, &meta))
		return false;

	snprintf(out, len, PKG_DIR "/%s/%s/%s", branch, arch, meta.file);

	return !access(out, R_OK) && pkg_digest_ok(out, &meta);
}

struct pkg_job {
	char path[256];
	struct mesh_pkg_meta meta;
	mesh_pkg_ready cb;
	void *priv;
};

static void download_ready(void *priv, bool ok, char *data, size_t len)
{
	struct pkg_job *job = priv;

	ok = ok && pkg_digest_ok(job->path, &job->meta);

	if (!ok)
		unlink(job->path);

	if (job->cb)
		job->cb(job->priv, ok);

	free(job);
}

bool mesh_pkg_download(const char *branch, const char *arch, const char *name,
		       mesh_pkg_ready cb, void *priv)
{
	char url[MESH_URL_MAX + MESH_NAME_MAX + 8], dir[224];
	struct pkg_job *job;

	job = calloc(1, sizeof(*job));
	if (!job)
		return false;

	job->cb = cb;
	job->priv = priv;

	if (!mesh_pkg_known(branch, arch, name, &job->meta) ||
	    !mesh_pkg_feed_url(branch, arch, url, sizeof(url))) {
		free(job);

		return false;
	}

	snprintf(dir, sizeof(dir), PKG_DIR "/%s/%s", branch, arch);
	mesh_dir_ensure(PKG_DIR);
	{
		char part[224];
		char *slash;

		snprintf(part, sizeof(part), "%s", dir);
		slash = strrchr(part, '/');
		if (slash) {
			*slash = 0;
			mkdir(part, 0755);
		}
	}
	mkdir(dir, 0755);

	snprintf(job->path, sizeof(job->path), "%s/%s", dir, job->meta.file);

	if (pkg_digest_ok(job->path, &job->meta)) {
		if (cb)
			cb(priv, true);

		free(job);

		return true;
	}

	snprintf(url + strlen(url), sizeof(url) - strlen(url), "/%s", job->meta.file);

	if (!mesh_pkg_get(url, job->path, download_ready, job)) {
		free(job);

		return false;
	}

	return true;
}

struct sync_state {
	bool ok;
	bool done;
};

static bool sync_wait(struct sync_state *s)
{
	int waited = 0;

	while (!s->done && waited < SYNC_WAIT_MAX) {
		uloop_run_timeout(SYNC_WAIT_STEP);
		waited += SYNC_WAIT_STEP;
	}

	return s->done && s->ok;
}

static void probe_ready(void *priv, bool ok, char *data, size_t len)
{
	struct sync_state *s = priv;

	s->ok = ok;
	s->done = true;
	uloop_end();
}

bool mesh_pkg_probe(const char *url)
{
	struct sync_state s = { 0 };

	if (!mesh_pkg_get(url, "/dev/null", probe_ready, &s))
		return false;

	return sync_wait(&s);
}

static void sync_cb(void *priv, bool ok)
{
	struct sync_state *s = priv;

	s->ok = ok;
	s->done = true;
	uloop_end();
}

bool mesh_pkg_sync(const char *branch, const char *arch, const char *name)
{
	struct sync_state s = { 0 };

	if (!mesh_pkg_refresh(branch, arch, name, sync_cb, &s))
		return false;

	if (!sync_wait(&s))
		return false;

	memset(&s, 0, sizeof(s));

	if (!mesh_pkg_download(branch, arch, name, sync_cb, &s))
		return false;

	return sync_wait(&s);
}

int mesh_pkg_newer(const char *have, const char *want)
{
	unsigned long a, b;
	const char *pa = have, *pb = want;

	if (!have || !want || !have[0] || !want[0])
		return 0;

	while (*pa || *pb) {
		char *ea, *eb;

		a = strtoul(pa, &ea, 10);
		b = strtoul(pb, &eb, 10);

		if (a != b)
			return b > a ? 1 : -1;

		if (*ea != *eb)
			return strcmp(eb, ea) > 0 ? 1 : -1;

		if (!*ea)
			break;

		pa = ea + 1;
		pb = eb + 1;
	}

	return 0;
}
