/* Behavioural harness for srcs/mod/msglimit.c.
 * Links the real msglimit.o against an in-memory sqlite db and stubs for the
 * Discord REST calls, then replays gateway event sequences. */
#include "mod/msglimit.h"
#include "utils/utils.h"
#include <concord/discord.h>
#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* ---- stubs -------------------------------------------------------------- */
static sqlite3 *g_db;
sqlite3 *customcom_get_db(void) { return g_db; }
u64snowflake get_app_id(void) { return 999; }
UserCtx get_ctx_from_message(const struct discord_message *e) {
  (void)e;
  UserCtx c = {0};
  return c;
}
bool check_perm_byrole(const UserCtx *c, u64snowflake a[], int n) {
  (void)c; (void)a; (void)n;
  return true;
}
#define MAXDEL 64
static u64snowflake deleted[MAXDEL];
static int ndeleted;
CCORDcode discord_delete_message(struct discord *client,
                                 u64snowflake channel_id,
                                 u64snowflake message_id,
                                 struct discord_delete_message *params,
                                 struct discord_ret *ret) {
  (void)client; (void)channel_id; (void)params; (void)ret;
  if (ndeleted < MAXDEL)
    deleted[ndeleted++] = message_id;
  return CCORD_OK;
}
static char last_reply[512];
CCORDcode discord_create_message(struct discord *client,
                                 u64snowflake channel_id,
                                 struct discord_create_message *params,
                                 struct discord_ret_message *ret) {
  (void)client; (void)channel_id; (void)ret;
  snprintf(last_reply, sizeof last_reply, "%s",
           params && params->content ? params->content : "");
  return CCORD_OK;
}

/* ---- helpers ------------------------------------------------------------ */
#define GUILD 1155152569040130101ULL
#define USER 4242ULL
#define DISCORD_EPOCH 1420070400000ULL
static int failures;
#define CHECK(cond, ...)                                                       \
  do {                                                                         \
    if (!(cond)) {                                                             \
      failures++;                                                              \
      printf("  FAIL %s:%d: ", __FILE__, __LINE__);                            \
      printf(__VA_ARGS__);                                                     \
      printf("\n");                                                            \
    }                                                                          \
  } while (0)

static u64snowflake seq;
/* snowflake created `ago_s` seconds ago */
static u64snowflake snow(long ago_s) {
  unsigned long long ms = (unsigned long long)time(NULL) * 1000ULL -
                          (unsigned long long)ago_s * 1000ULL;
  return ((ms - DISCORD_EPOCH) << 22) | (++seq & 0xFFF);
}

static struct discord_user author = {.id = USER};
static struct discord_attachment one_att = {.id = 1};
static struct discord_attachments atts = {.size = 1, .array = &one_att};

static struct discord_message msg(u64snowflake id, const char *content,
                                  bool attachment) {
  struct discord_message m = {0};
  m.id = id;
  m.channel_id = 77;
  m.guild_id = GUILD;
  m.author = &author;
  m.content = (char *)content;
  m.timestamp = ((id >> 22) + DISCORD_EPOCH);
  if (attachment)
    m.attachments = &atts;
  return m;
}

static bool was_deleted(u64snowflake id) {
  for (int i = 0; i < ndeleted; i++)
    if (deleted[i] == id)
      return true;
  return false;
}

static int count_of(const char *col) {
  char sql[256];
  snprintf(sql, sizeof sql,
           "SELECT COALESCE(SUM(%s),0) FROM msglimit_counts WHERE guild_id=%llu"
           " AND user_id=%llu",
           col, (unsigned long long)GUILD, (unsigned long long)USER);
  sqlite3_stmt *st;
  sqlite3_prepare_v2(g_db, sql, -1, &st, NULL);
  int v = sqlite3_step(st) == SQLITE_ROW ? sqlite3_column_int(st, 0) : -1;
  sqlite3_finalize(st);
  return v;
}

static void set_limit(const char *type, int limit) {
  char content[128];
  snprintf(content, sizeof content, "%s %llu %d", type,
           (unsigned long long)USER, limit);
  struct discord_user admin = {.id = 1};
  struct discord_message m = {0};
  m.guild_id = GUILD;
  m.channel_id = 77;
  m.author = &admin;
  m.content = content;
  msglimit_command(NULL, &m);
}

static void reset(void) {
  if (g_db)
    sqlite3_close(g_db);
  sqlite3_open(":memory:", &g_db);
  msglimit_db_init();
  ndeleted = 0;
}

/* ---- scenarios ---------------------------------------------------------- */
static void t_embed_update_does_not_delete_allowed_message(void) {
  puts("embed MESSAGE_UPDATE on an allowed message after the user hit the limit");
  reset();
  set_limit("media", 2);
  u64snowflake a = snow(30), b = snow(20), c = snow(10);
  struct discord_message ma = msg(a, "https://a.example", false);
  struct discord_message mb = msg(b, "https://b.example", false);
  struct discord_message mc = msg(c, "https://c.example", false);
  CHECK(!msglimit_enforce(NULL, &ma), "1st media should pass");
  CHECK(!msglimit_enforce(NULL, &mb), "2nd media should pass");
  CHECK(msglimit_enforce(NULL, &mc), "3rd media should be blocked");
  /* Discord now unfurls the link of message b and fires MESSAGE_UPDATE */
  msglimit_enforce_edit(NULL, &mb);
  CHECK(!was_deleted(b), "allowed message b was deleted by its embed update");
  msglimit_enforce_edit(NULL, &ma);
  CHECK(!was_deleted(a), "allowed message a was deleted by its embed update");
}

static void t_create_then_update_counts_once(void) {
  puts("a link message is counted once despite CREATE + UPDATE");
  reset();
  set_limit("media", 5);
  u64snowflake a = snow(5);
  struct discord_message ma = msg(a, "https://a.example", false);
  msglimit_enforce(NULL, &ma);
  msglimit_enforce_edit(NULL, &ma);
  msglimit_enforce_edit(NULL, &ma);
  CHECK(count_of("media_count") == 1, "media_count=%d, want 1",
        count_of("media_count"));
}

static void t_text_to_media_edit_moves_bucket(void) {
  puts("editing a text message into a link moves it from text to media");
  reset();
  set_limit("text", 5);
  set_limit("media", 5);
  u64snowflake a = snow(5);
  struct discord_message ma = msg(a, "hello", false);
  msglimit_enforce(NULL, &ma);
  CHECK(count_of("text_count") == 1, "text_count=%d, want 1",
        count_of("text_count"));
  struct discord_message ma2 = msg(a, "hello https://x.example", false);
  msglimit_enforce_edit(NULL, &ma2);
  CHECK(count_of("text_count") == 0, "text_count=%d, want 0 (double counted)",
        count_of("text_count"));
  CHECK(count_of("media_count") == 1, "media_count=%d, want 1",
        count_of("media_count"));
}

static void t_text_to_media_edit_still_enforced(void) {
  puts("editing a link into a text message cannot bypass the media limit");
  reset();
  set_limit("media", 1);
  u64snowflake a = snow(20), b = snow(10);
  struct discord_message ma = msg(a, "https://a.example", false);
  CHECK(!msglimit_enforce(NULL, &ma), "1st media should pass");
  struct discord_message mb = msg(b, "plain", false);
  CHECK(!msglimit_enforce(NULL, &mb), "text (no text limit) should pass");
  struct discord_message mb2 = msg(b, "plain https://b.example", false);
  msglimit_enforce_edit(NULL, &mb2);
  CHECK(was_deleted(b), "text->media edit over the media limit not deleted");
}

static void t_media_to_text_edit_frees_slot(void) {
  puts("removing the link from a counted message frees the media slot");
  reset();
  set_limit("media", 1);
  u64snowflake a = snow(20), b = snow(10);
  struct discord_message ma = msg(a, "https://a.example", false);
  CHECK(!msglimit_enforce(NULL, &ma), "1st media should pass");
  struct discord_message ma2 = msg(a, "no link anymore", false);
  msglimit_enforce_edit(NULL, &ma2);
  struct discord_message mb = msg(b, "https://b.example", false);
  CHECK(!msglimit_enforce(NULL, &mb), "slot freed by edit should be usable");
}

static void t_rejected_messages_do_not_consume_budget(void) {
  puts("deleted (over-limit) messages do not burn budget");
  reset();
  set_limit("text", 1);
  struct discord_message m1 = msg(snow(30), "one", false);
  struct discord_message m2 = msg(snow(20), "two", false);
  CHECK(!msglimit_enforce(NULL, &m1), "1st text should pass");
  CHECK(msglimit_enforce(NULL, &m2), "2nd text should be blocked");
  CHECK(count_of("text_count") == 1, "text_count=%d, want 1",
        count_of("text_count"));
  set_limit("text", 2);
  struct discord_message m3 = msg(snow(10), "three", false);
  CHECK(!msglimit_enforce(NULL, &m3),
        "after raising limit to 2, the 2nd allowed message was blocked");
}

static void t_old_message_edit_ignored(void) {
  puts("edits to messages from a previous UTC day are ignored");
  reset();
  set_limit("media", 1);
  struct discord_message today = msg(snow(5), "https://a.example", false);
  CHECK(!msglimit_enforce(NULL, &today), "1st media should pass");
  u64snowflake old = snow(3 * 86400);
  struct discord_message mo = msg(old, "https://old.example", false);
  mo.timestamp = 0; /* partial payload */
  msglimit_enforce_edit(NULL, &mo);
  CHECK(!was_deleted(old), "edit of a 3-day-old message deleted it");
  CHECK(count_of("media_count") == 1, "media_count=%d, want 1",
        count_of("media_count"));
}

static void t_unknown_media_edit_counted(void) {
  puts("a same-day message edited to add media is counted (no ledger row)");
  reset();
  set_limit("media", 1);
  struct discord_message ma = msg(snow(20), "https://a.example", false);
  CHECK(!msglimit_enforce(NULL, &ma), "1st media should pass");
  u64snowflake b = snow(10);
  struct discord_message mb = msg(b, "file", true);
  msglimit_enforce_edit(NULL, &mb);
  CHECK(was_deleted(b), "media added by edit beyond the limit not deleted");
}

static void t_duplicate_create_counted_once(void) {
  puts("a replayed MESSAGE_CREATE is not counted or deleted twice");
  reset();
  set_limit("text", 1);
  struct discord_message m1 = msg(snow(10), "one", false);
  CHECK(!msglimit_enforce(NULL, &m1), "1st text should pass");
  CHECK(!msglimit_enforce(NULL, &m1), "replay of an allowed message blocked");
  CHECK(count_of("text_count") == 1, "text_count=%d, want 1",
        count_of("text_count"));
}

static void t_command_parsing(void) {
  puts("+msglimit rejects malformed limits");
  reset();
  set_limit("text", 3);
  CHECK(strstr(last_reply, "set to 3") != NULL, "reply: %s", last_reply);
  struct discord_user admin = {.id = 1};
  struct discord_message m = {0};
  m.guild_id = GUILD;
  m.channel_id = 77;
  m.author = &admin;
  m.content = "text 4242 5abc";
  msglimit_command(NULL, &m);
  CHECK(strstr(last_reply, "usage") != NULL, "'5abc' accepted: %s", last_reply);
  m.content = "text 4242 99999999999";
  msglimit_command(NULL, &m);
  CHECK(strstr(last_reply, "usage") != NULL, "overflow accepted: %s",
        last_reply);
}

static void t_migrates_old_dedupe_table(void) {
  puts("existing msglimit_counted rows are migrated into the ledger");
  if (g_db)
    sqlite3_close(g_db);
  sqlite3_open(":memory:", &g_db);
  char day[16];
  time_t now = time(NULL);
  strftime(day, sizeof day, "%Y-%m-%d", gmtime(&now));
  u64snowflake a = snow(5);
  char sql[512];
  snprintf(sql, sizeof sql,
           "CREATE TABLE msglimit_counted (message_id INTEGER, bucket TEXT, "
           "day TEXT, PRIMARY KEY(message_id, bucket));"
           "INSERT INTO msglimit_counted VALUES (%llu, 'media_count', '%s');",
           (unsigned long long)a, day);
  sqlite3_exec(g_db, sql, NULL, NULL, NULL);
  msglimit_db_init();
  ndeleted = 0;
  set_limit("media", 1);
  snprintf(sql, sizeof sql,
           "INSERT INTO msglimit_counts (guild_id,user_id,day,media_count) "
           "VALUES (%llu,%llu,'%s',1);",
           (unsigned long long)GUILD, (unsigned long long)USER, day);
  sqlite3_exec(g_db, sql, NULL, NULL, NULL);
  struct discord_message ma = msg(a, "https://a.example", false);
  msglimit_enforce_edit(NULL, &ma);
  CHECK(!was_deleted(a), "pre-upgrade counted message deleted on edit");
  CHECK(count_of("media_count") == 1, "media_count=%d, want 1",
        count_of("media_count"));
  sqlite3_stmt *st;
  CHECK(sqlite3_prepare_v2(g_db, "SELECT 1 FROM msglimit_counted", -1, &st,
                           NULL) != SQLITE_OK,
        "old table not dropped");
  sqlite3_finalize(st);
  /* init must be idempotent on an already-migrated db */
  msglimit_db_init();
  msglimit_enforce_edit(NULL, &ma);
  CHECK(!was_deleted(a), "message deleted after re-init");
}

int main(void) {
  t_migrates_old_dedupe_table();
  t_embed_update_does_not_delete_allowed_message();
  t_create_then_update_counts_once();
  t_text_to_media_edit_moves_bucket();
  t_text_to_media_edit_still_enforced();
  t_media_to_text_edit_frees_slot();
  t_rejected_messages_do_not_consume_budget();
  t_old_message_edit_ignored();
  t_unknown_media_edit_counted();
  t_duplicate_create_counted_once();
  t_command_parsing();
  if (g_db)
    sqlite3_close(g_db);
  printf(failures ? "\n%d FAILURE(S)\n" : "\nALL PASSED\n", failures);
  return failures ? 1 : 0;
}
