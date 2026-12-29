# Make this project yours

A recruiter will ask you to explain it. Work through this guide until you can answer without reading.

## Learn it in this order

1. **Use it.** Check ten real messages from your phone. Note what it gets wrong.
2. **`backend/app/engine/analyzer.py`** turns a message into a score. Follow one message through it.
3. **`backend/app/engine/signals.py`** holds the warning signs. Add one of your own, with a test.
4. **`backend/app/service.py`** shows check, report and process: the three main actions.
5. **`backend/app/campaigns.py`** groups similar messages. This is the best part to explain in interviews.
6. **`backend/app/queue.py`** moves work to the worker and sends live updates.
7. **`frontend/src/pages/Check.tsx`** is the main screen, and **`frontend/src/components/Charts.tsx`** draws every graph without a chart library.

## Make it real

1. Put the code in your own GitHub repository with small, honest commits as you change things.
2. Host it (any service that runs a Dockerfile with PostgreSQL and Redis). Set `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `ENVIRONMENT=production`, `PUBLIC_URL`, and `TRUST_PROXY=true` if the host puts a proxy in front. Run a second process with `python -m app.worker`.
3. Create a Telegram bot with @BotFather and share it with family, friends and your college.
4. Each week, collect messages it got wrong (with permission, personal details removed), fix them, and measure again on new messages.
5. Record real numbers: people using it, messages checked, scams found.

Good first features to build yourself: read text from screenshots, add your own language, add a browser extension, or send a weekly email summary.

## Resume lines

Use only what is true for you, and replace the brackets with your own numbers. Say that you used AI help if asked.

**Software engineer or full stack**
> Built and deployed ScamTrace, a real-time scam detection platform (FastAPI, React, PostgreSQL, Redis, WebSockets, Docker) used by [N] people. Queue-based design processes 95% of reports in under [N] ms and recovers jobs after a worker crash.

**Data analyst**
> Analysed [N] scam reports with SQL (window functions, moving averages, Pareto) and built a dashboard showing trends by type and state. Found that [your finding].

**Machine learning or data science**
> Trained a scam classifier with grouped cross-validation to prevent data leakage, and combined it with explainable rules. Raised detection on unseen messages from [N]% to [N]% at a [N]% false alarm rate.

**QA or code analyst**
> Wrote [N] automated tests across two database setups with linting and CI. Tests cover privacy, abuse limits, retry safety and malformed input.

## Questions to expect

**Why not only machine learning?** People need reasons they can check. Rules give reasons. The model helps with wording the rules do not know, but it raised false alarms on genuine bank notices, so it may only say "be careful".

**What went wrong, and what did you do?** On the messages used for tuning, the engine scored 100%. On unseen ones it caught only 17 or 18 of 30. That gap is overfitting. Fixes: more varied training data, broader warning signs, letting the model raise a caution, and a "confirm first" note. On the next unseen set it warned on 21 of 30, plus 3 with the note.

**How did you make it faster?** Measuring showed that checking a message takes about 1.4 ms, yet the server managed only 148 checks a second. Every check was updating the same database row, so requests waited in line. Now totals are counted in memory and saved every 3 seconds, and the server runs two processes: 316 a second. Reports are still saved at once, because losing one matters and losing a few seconds of totals does not.

**How does the dashboard stay fresh but fast?** Statistics are cached for a minute under a version number. Each new report raises the number, so an old copy is never shown.

**Why a character?** People feel ashamed or scared after a scam message, and a cold error page makes that worse. Mitra speaks first, stays calm, and asks the question a friend would ask: "Did you already pay or share a code?" The answer opens the steps that matter most. Decoration never replaces information: every verdict is also plain text, and screen readers skip the pictures.

**Why those colours and that font?** Marigold is kept for the highlighter and red for danger, so colour always carries meaning. Atkinson Hyperlegible was designed for people with low vision and keeps similar letters apart, which matters when a fake link swaps an l for an I.

**How do translations stay complete?** A test compares every language with English and fails if a sentence or a blank such as {n} is missing.

**What is data leakage here?** Several training messages are variations of one pattern. If some were in training and others in testing, the score would be falsely high. Grouped cross-validation keeps each pattern on one side.

**How do you find similar messages quickly?** Cut each message into 5-letter pieces. MinHash turns the pieces into 128 numbers whose matches estimate how much two messages overlap. LSH splits those into 32 bands and looks each band up in a database index, so only likely matches are compared.

**Why a queue?** The person gets an answer at once and the slower work happens after. If a worker crashes, Redis Streams keeps the job unconfirmed and another worker takes it.

**What if the same job runs twice?** The worker locks the report row and checks its status, so the second run does nothing. That is called idempotency.

**What if two workers get the same new scam together?** A PostgreSQL advisory lock lets only one group reports at a time, so duplicate campaigns are not created. The cost: grouping does not speed up with more workers. At larger scale, lock per LSH bucket instead.

**How do you stop false reports about an innocent person?** Three different reporters are needed, moderators can dismiss a campaign, and numbers are never listed.

**Why not open the links to check them?** It could tell the scammer the number is active, and would let attackers use our server to reach private systems (SSRF).

**Precision or recall: which matters more?** A missed scam can cost someone their savings. Too many false alarms make people ignore warnings. That is why there are three levels instead of yes or no.
