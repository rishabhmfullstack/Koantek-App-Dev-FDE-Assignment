# Demo walkthrough

Allow about eight minutes. Start the local app with the seeded data, open Overview and select Asha. For a cloud demonstration, use workspace sign-in; the local account dropdown is disabled there.

## 1. Introduce the problem — one minute

“Consultants solve similar problems across separate engagements, but it can be hard to find the right person to ask. This application brings their skills and project context into one place and gives both sides a way to track a knowledge-sharing request.”

Show the dashboard counts, recommendations and recent collaboration activity.

## 2. Show a profile — one minute

Open My profile. Update the professional summary, add FastAPI with Advanced proficiency, save and refresh. Show that the values remain.

Explain that availability and proficiency give colleagues more context than a list of keywords. Open Engagements and point out the domain, technologies and assistance needed. Use fictional project details throughout.

## 3. Find a colleague — one minute

Open Consultant directory. Filter by Python, Expert and Available. Open Ben's profile and show his experience, skills and engagement context.

“The search runs against shared records, so a consultant can discover expertise outside their immediate project.”

## 4. Explain a match — one minute

Open Matchmaker, select Python and FastAPI, set Finance as the domain and run matching. Read one result's explanation.

“Half of the score comes from skill coverage. Proficiency, availability, timezone and domain provide the rest. Asha is excluded from her own results.”

Clarify that the timezone score is a rough collaboration signal and does not book a meeting.

## 5. Complete a request — two minutes

As Asha, open Ben's profile and send a Knowledge Sharing request titled `Review retry architecture`. Show it in Outgoing with Pending status.

In the local demo, switch to Ben and wait for the reload. Open Incoming, accept the request and confirm. Complete it, then switch back to Asha and show the updated status and history.

“Both people can follow progress without being online at the same time. Declined and cancelled requests also keep their history.”

For cloud access, this sequence needs two authorized workspace users. The single-user cloud checks and local two-account test results are in TEST_REPORT.md.

## 6. Describe the implementation — one minute

“React handles the pages and forms. FastAPI checks the inputs, permissions and lifecycle rules. PostgreSQL stores the records locally, and the deployed version uses Lakebase. Databricks Apps hosts the backend and compiled frontend, with configuration managed through a bundle.”

Mention the tested profile, project and request persistence after app redeployment. Keep credentials and private logs off-screen.

## 7. Close with value and next steps — one minute

“The goal is to make expertise easier to find and knowledge sharing easier to follow. Notifications, organization visibility controls and collaboration analytics are possible next steps.”

Remaining checks are the full lifecycle between two real workspace users, long-duration credential recovery and hosted CI.

## Common questions

| Question | Answer |
|---|---|
| Does it book a meeting? | It tracks an asynchronous request with an optional preferred date. |
| Can someone edit my profile? | Only the signed-in profile owner can edit it. |
| Is client information shared? | Project descriptions should contain non-confidential technical context. |
| What does the score mean? | It summarizes relevant skills and collaboration factors. It is not a performance rating. |
