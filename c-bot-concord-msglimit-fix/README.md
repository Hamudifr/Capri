# msglimit fix for MurasakinoNll/c-bot-concord

Patch against `main` @ `f25356f`. It only changes `srcs/mod/msglimit.c` and applies cleanly to that commit.

```sh
cd c-bot-concord
git am /path/to/0001-msglimit-judge-each-message-once.patch
make
```

The full list of fixes is in the commit message. On startup, rows in the old `msglimit_counted` table are moved into the new `msglimit_ledger` table, and the old table is dropped.

## Test harness

`test_msglimit.c` links the real `msglimit.o` against an in-memory SQLite database. It replaces the Discord REST calls with stubs and replays sequences of gateway events. It was not added to the bot repo because it relies on those stubs.

```sh
INC="-Iinclude -Iinclude/utils -Iinclude/mod -Iinclude/customcom -Iconcord/include"
cc -std=gnu11 -Wall -Wextra -fsanitize=address,undefined $INC \
   test_msglimit.c srcs/mod/msglimit.c -lsqlite3 -o test_msglimit && ./test_msglimit
```

Results: the original code fails 12 checks. The patched code passes all 11 scenarios with ASan and UBSan enabled.
