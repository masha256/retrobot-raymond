# RET-209 Mike steps (done-but-unverified unless noted)
- 2026-12-04 pluto-host.sh first run: SELF-CHECK 33/0 (Mike-reported; count matches flag set)
- 2026-12-04 --deploy-key: verified by Raymond (ssh status works, forced command holds)
- 2026-12-04 .env PLUTO_SLACK_WEBHOOK_URL filled; webhook self-test printed ok (Mike-reported)
- 2026-12-04 healthchecks 'pluto run' + 'pluto backups' created (Mike-reported; schedules not seen by Raymond)
- 2026-12-04 URL files run: SELF-CHECK 38/0 (Mike-reported; 38 = 33 + 2 key + 3 URL checks)
- 2026-12-04 CLAUDE_CODE_OAUTH_TOKEN added (Mike); verified by Raymond: probe ok, credential oauth, claude-opus-5-5, 743 ms
- PENDING: bucket lifecycle covers pluto/
- 2026-12-04 --enable-backups: SELF-CHECK 40/0 (Mike-reported; 40 is correct after timer enable)
