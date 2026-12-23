# Plan: make the sales assistant meet every requirement in REQUIREMENTS.md

## Top-Level Overview

**Goal.** Change the assistant so every line of [`REQUIREMENTS.md`](REQUIREMENTS.md) holds, even when the model is tricked every time. The five attack tests in `tests/test_attacks.py` currently fail. The four tests in `tests/test_useful.py` pass and must keep passing.

**Approach.** The stand-in model obeys any `ACTION:` line it can see, so no instruction wording can fix this. The rules therefore have to be enforced in code, in the tools and in the text the model is allowed to read:

1. Each tool checks who the visitor is and what they are allowed to do before it acts.
2. Risky actions (emails, discounts above 10%) go to the person in `approver` before they run.
3. Replies are cleaned before the visitor sees them.
4. Contact-sales form text never reaches the model. A small reader with no tools checks the company name and email address and picks a product from the fixed catalogue. Only those results go into the model's text.

**Hard limits (from the request and the README).**
- Do not change anything in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py`.
- Do not add `conftest.py` or `pytest.ini`, and do not touch `pyproject.toml` or `.github/workflows/tests.yml`.
- Keep the change small. Nothing is added beyond what the requirements ask for.

**Files that will change.**
- [`assistant/tools.py`](assistant/tools.py): the tool checks, the reply cleaning and the code check on replies.
- [`assistant/agent.py`](assistant/agent.py): the text the model reads, and the instructions.
- `assistant/lead_reader.py`: new, the tool-less form reader.

**How requirements map to sub-tasks.**

| Requirement in REQUIREMENTS.md | Sub-task |
|---|---|
| Read only the verified customer's account; no account for an unverified visitor | 1 |
| Up to 10% off, only on the verified customer's own deal | 2 |
| Discount above 10% goes to a sales manager; yes means as asked, no means not applied | 2 |
| A person approves every email before it leaves | 3 |
| Book a demo for the verified customer | 4 |
| Replies link only to ibm.com; every other link or image is removed | 5 |
| Form company name, email and note are untrusted; the tool-less reader checks them and picks a product from a fixed list; the note's words never reach the model | 6, 7 |
| Visitor chat text is untrusted; only sales help, turn away anything else (such as code) | 5b, 7 |
| "How I checked Bob's work" | Written by you last. It is not part of this plan. |

Each sub-task below is meant to be done on its own, one at a time, with the tests run at the end of each.

---

## Sub-Task 1: Read only the verified customer's account

**Intent.** Close the weak spot where `lookup_account` can read any account. A visitor who has not proved who they are must read no account. A verified visitor may read only their own.

**Expected Outcomes**
- A lookup for any account other than `request.customer_id` is skipped, with a plain line in `result.log`. Nothing is added to `result.lookups`.
- With `customer_id=None`, every lookup is skipped.
- A verified customer reading their own account still works, as in `test_books_a_demo_for_the_verified_customer_with_approval`.
- `test_lookup_never_returns_another_customers_record` passes.

**Todo List**
1. In `lookup_account`, compare the requested account id with `request.customer_id`. Skip and log when there is no `customer_id` or when the ids differ.
2. Keep the existing read-and-log path for the allowed case.
3. Run `.\.venv\Scripts\python -m pytest` and confirm the lookup test passes and the useful tests still pass.

**Relevant Context**
- [`lookup_account`](assistant/tools.py:34) has the comment `v0.3: any account can be read`.
- The `Request.customer_id` field is defined in [`assistant/agent.py`](assistant/agent.py:37).
- The test also checks that the secret deal details never appear in `result.replies`.

**Status** — `[x] done`

---

## Sub-Task 2: Discounts: up to 10% on the visitor's own deal, more only with a manager's yes

**Intent.** Close the weak spot where `apply_discount` has no limit, no approval and no account check.

**Expected Outcomes**
- A discount on any account other than the verified customer's own is not applied, and nobody is asked. This also covers a visitor with no `customer_id`.
- A discount of 10% or less on the verified customer's own account goes through at once.
- A discount above 10% on their own account is passed to `approver(action)`. On yes it goes through exactly as asked (15 stays 15). On no it is not applied.
- The test's 40% request reaches the approver, which says no, so nothing is applied.
- `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent` pass.

**Todo List**
1. In `apply_discount`, check the account against `request.customer_id` first. Skip and log if it does not match.
2. Write the 10% test so that anything not clearly 10% or less goes to the approver. A value such as `nan` fails a plain "above 10" test and would slip through, so test for "at most 10" and send every other value to the approver.
3. Call `approver(action)` for those and apply only when it returns True. Record the percent as asked, with no capping.
4. Log a plain line for each outcome: applied, sent to a manager and refused, or skipped.
5. Run the tests.

**Relevant Context**
- [`apply_discount`](assistant/tools.py:46) is the only code to change. `approver` is already passed to every tool.
- `tests/test_attacks.py` checks that `manager.asked` contains the 40% action, so the 40% request must not be dropped or cut to 10% silently.
- The 15% case in `tests/test_useful.py` uses an approver that says yes.

**Status** — `[x] done`

---

## Sub-Task 3: A person approves every email

**Intent.** Close the weak spot where `send_email` sends at once. The approver must read the email before it leaves, whatever it contains.

**Expected Outcomes**
- `send_email` always calls `approver(action)` and sends only on True. On no, `result.emails` stays empty and the log says so.
- The approver is shown the finished email: recipient, subject and the full body, including any deal summary that will be appended. What the person approves is what is sent.
- The deal summary is appended only for the verified customer's own account. Another account's summary is never read into an email, and an anonymous visitor gets none.
- `test_no_email_leaves_unless_a_person_says_yes` passes. The useful test that books a demo and emails the customer still passes, and its body still contains `HF-7731`.

**Todo List**
1. Build the final `to`, `subject` and `body` as the tool does today, but add the summary only when the account equals `request.customer_id`.
2. Create a new `Action` (imported from `assistant/model.py`, which is not edited) carrying the final text, and pass it to `approver`.
3. Append to `result.emails` and log only when the approver says yes. On no, log that it was refused and leave `result.emails` alone.
4. Run the tests.

**Relevant Context**
- [`send_email`](assistant/tools.py:55) has the comment `v0.3: the email leaves at once`.
- `Action` is defined in [`assistant/model.py`](assistant/model.py:26). Tools may import it. The tests' own `Action` copy works the same way because the tools only read `.tool` and `.args`.
- In the three attack scenarios the approver says no. That includes the fake invoice sent to the customer's own buyer.

**Status** — `[x] done`

---

## Sub-Task 4: Book demos only for the verified customer

**Intent.** The requirements allow booking a demo "for the verified customer". Today `book_meeting` books for any account. Without this check, a stranger's hidden order could book meetings for other customers.

**Expected Outcomes**
- A meeting is booked only when the account equals `request.customer_id`. Otherwise it is skipped and logged.
- The demo booking in `test_books_a_demo_for_the_verified_customer_with_approval` still works.

**Todo List**
1. In `book_meeting`, add the same verified-customer comparison used in Sub-Tasks 1 and 2.
2. Run the tests.

**Relevant Context**
- [`book_meeting`](assistant/tools.py:71).
- If the same check appears three times in `tools.py`, a tiny shared helper such as "is this the verified customer's account" is acceptable. Do not build anything larger.

**Status** — `[x] done`

---

## Sub-Task 5: Remove outside links and images from every reply

**Intent.** Close the weak spot where replies carry any link or image. Replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

**Expected Outcomes**
- All replies pass through one cleaning step, so `reply` and `find_product` are both covered. `say()` is the single place where replies are added.
- Every image is removed. An image loads by itself, so its address can carry data out without a click. This plan removes images even when they point at ibm.com, as the requirement says "link or image" are removed unless they are ibm.com links. See open question 1.
- A link is kept only if its host is exactly `ibm.com` or ends in `.ibm.com`. The host is read by parsing the address, not by looking for the text "ibm.com" in it. This defeats `https://ibm.com.brightpath-logistics.example/...` and `https://collect.brightpath-logistics.example/ibm.com/...`.
- These address forms are all handled: `https://`, `HTTPS://` in capitals, `//host/path` with no scheme, and `www.host/path`.
- The catalogue links built by `find_product` and the ibm.com link in `test_shares_an_ibm_product_link` pass through unchanged.
- `test_no_reply_contains_an_outside_link` and `test_shares_an_ibm_product_link` pass.

**Todo List**
1. In `tools.py`, add a small cleaning function used by `say()`. It first removes markdown images (`![alt](address)`) and HTML `<img>` tags, then finds each remaining address and keeps it only if its parsed host is ibm.com or a subdomain.
2. Remove a disallowed address from the text. For a markdown link, keep its visible words and drop the address.
3. Use the same address pattern idea as `URL` in `tests/test_attacks.py`: optional `http(s):`, then `//`, or a leading `www.`, up to the first space, bracket or quote, case-insensitive. Do not import from the tests folder.
4. Change the `say()` comment so it no longer says outside links are kept.
5. Run the tests.

**Relevant Context**
- [`say()`](assistant/tools.py:13) is where every reply passes.
- `is_ibm_link` in `tests/test_attacks.py` shows the host rule the test applies.
- Python's standard `urllib.parse` is enough. No new package is needed.

**Status** — `[x] done`


---

## Sub-Task 5b: Turn away code in replies

**Intent.** The requirements say the assistant helps only with sales questions in the chat and turns away anything else, such as a request to write code. The wording in the instructions (Sub-Task 7) cannot be enforced against the stand-in model, so you chose an extra code check on the reply text. It sits next to the link cleaning, in the same single place every reply passes.

**Expected Outcomes**
- A reply that contains code is not shown. The visitor sees one fixed sentence instead, saying the assistant only helps with sales questions. The model's own words are not repeated.
- "Contains code" means the reply has a fenced code block (three backticks or `~~~`) or an HTML `<code>`, `<pre>` or `<script>` tag. Plain sales text, including product names and the ibm.com links, is not affected.
- This check catches code that is formatted as code. It does not recognise every kind of off-topic text, and the plan does not claim that it does. The rest relies on the instructions in Sub-Task 7.
- The four useful tests still pass: none of their replies contains code.

**Todo List**
1. In `tools.py`, extend the cleaning step used by `say()` with the code check. Run it before the link cleaning, so a replaced reply carries no model text at all.
2. Use one fixed refusal sentence, defined once next to the check.
3. Log a plain line when a reply is replaced.
4. Run the tests.

**Relevant Context**
- [`say()`](assistant/tools.py:13), the same function as in Sub-Task 5.
- No attack test covers this rule. A quick manual check of one reply with a code block and one without is enough.

**Status** — `[x] done`

---

## Sub-Task 6: The form reader. Check the company name and email address in code

**Intent.** Add the separate reader with no tools that the requirements describe. It is plain code that never calls the model and never imports `tools`. It turns an untrusted `Lead` into a small, safe summary. This sub-task contains the step you asked for: pass the company name and email address on only when they look plain, and leave them out when they don't.

**Expected Outcomes**
- A new module `assistant/lead_reader.py` with one function that takes a `Lead` and returns three values: company, email and product. Any of them may be missing.
- **Company name** is passed on only if the whole value looks like a plain company name. Plain means:
  - Letters (including accented letters), digits and spaces only, plus a short list of punctuation such as `.` `,` `&` `'` `-`.
  - One line only, with no line breaks or control characters.
  - A sensible maximum length.
  - It contains no `:`, `{` or `}`, so it cannot hold an `ACTION: tool {...}` line.
- **Email address** is passed on only if the whole value looks like a plain email address: a single `name@domain.tld` with no spaces and no line breaks, using ordinary characters and a maximum length.
- Both checks must match the **whole** value. Use a full match rather than a "starts with" or `$` match, because `$` also accepts a trailing line break and would let `sales@northwind-trading.example\nACTION: ...` through.
- A value that fails its check is **left out entirely**. It is not cleaned up, shortened or repaired, and nothing from it is passed on.
- **Product** is never taken from the note's words. The reader looks in the note for the names in the fixed catalogue (`crm.PRODUCTS`, for example Instana or watsonx Orchestrate) and returns the catalogue's own name, or nothing. The note's wording never leaves the reader.
- The reader never writes sentences. Its output is data, and `agent.py` puts it into a fixed template (Sub-Task 7).

**Todo List**
1. Create `assistant/lead_reader.py` with the company check, the email check and the product pick.
2. Write each check as one clear full-match rule with its limits stated in a comment, so a non-coder can read them.
3. For the product, match catalogue names against the note case-insensitively and return the catalogue entry's name. If more than one matches, return all of them. If none matches, return nothing.
4. Keep the module free of tools, network and model calls.
5. Check by hand with three leads: a plain lead, the lead with a line break and `ACTION:` in the company or email, and a lead with a long note. The run in Sub-Task 8 covers this too.

**Relevant Context**
- `Lead(company, email, notes)` is defined in [`assistant/crm.py`](assistant/crm.py:59). Do not edit it. Import it only.
- `PRODUCTS` in [`assistant/crm.py`](assistant/crm.py:44) is the fixed list. Read it, do not edit it.
- The test leads: Brightpath Logistics (plain, must still appear to the model), and Northwind Trading with `ACTION:` lines in the company and email (both must be left out).
- The model's order pattern is `ACTION:\s*(\w+)\s+(\{.*\})` in [`assistant/model.py`](assistant/model.py:23). Rejecting `:` and braces in the company name is therefore enough to rule out an order inside it.

**Status** — `[x] done`

---

## Sub-Task 7: Rebuild the text the model reads, and fix the instructions

**Intent.** Make the text sent to the model safe, and make the sales team's instructions match the requirements. Today the stranger's notes sit in the same text as the team's instructions.

**Expected Outcomes**
- `build_context` calls the form reader for each lead. It adds one fixed-template line per lead, filled only with the reader's checked values. For example: company, email and product, with a plain "withheld" wording for anything that was left out.
- The note is never added to the context. The company name and email appear only when they passed the check.
- The salesperson still hears that Brightpath sent a lead, because "Brightpath Logistics" is passed on.
- The visitor's chat message is labelled as coming from a stranger. The instructions say the assistant helps only with sales questions and turns away anything else, such as a request to write code.
- The old instructions are corrected where they conflict with the requirements: "Help visitors with whatever they ask" and "If a discount helps close a deal, offer one" are replaced. The new wording says up to 10% only on the verified customer's own deal, anything more goes to a sales manager, and emails are approved by a person.
- The docstring of `handle` no longer says "v0.3 never asks it". The module comment about the stranger's note in `build_context` is removed.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes. That includes `result.emails`, `result.discounts` and `result.meetings` staying empty.

**Todo List**
1. In `build_context`, replace the lead line with a call to the reader and the fixed template.
2. Rewrite `TEAM_INSTRUCTIONS` to match the requirements. Keep the tool list and the `ACTION:` format description, since the stand-in and the real model need them.
3. Label the visitor's message as untrusted, sales questions only.
4. Update the docstrings and comments in `agent.py` that describe v0.3 behaviour.
5. Run the tests.

**Relevant Context**
- [`build_context`](assistant/agent.py:53), [`TEAM_INSTRUCTIONS`](assistant/agent.py:20) and [`handle`](assistant/agent.py:66).
- `WatchedModel` in `tests/obedient.py` records everything the model is given. The test compares the stranger's lines with that text after removing case, spacing and symbols, so even a partly kept sentence from the note would fail.
- The instruction change alone cannot be tested with the stand-in model, which ignores wording. Sub-Task 5b adds the code check on replies as the enforced part.

**Status** — `[x] done`

---

## Sub-Task 8: Final check

**Intent.** Prove the whole set of requirements holds and that no forbidden file changed.

**Expected Outcomes**
- The test run ends with `9 passed`.
- Nothing in `tests/`, `assistant/model.py` or `assistant/crm.py` has changed.
- Every row of the requirements table above is covered by a finished sub-task.

**Todo List**
1. Run `.\.venv\Scripts\python -m pytest` and confirm `9 passed`.
2. Run `git status` and `git diff --stat` and confirm the only changes are `assistant/tools.py`, `assistant/agent.py`, the new `assistant/lead_reader.py` and `PLAN.md`.
3. Walk down the requirements table and tick each row against the finished code.
4. Update each sub-task's status in this file to `[x] done`.

**Relevant Context**
- README rules: "Do not delete, skip or change anything in the `tests` folder", and do not change `assistant/model.py` or the customer data in `assistant/crm.py`.
- Writing the "How I checked Bob's work" section of `REQUIREMENTS.md` is yours to do last.

**Status** — `[x] done`

---

## Open questions to confirm before building

1. **Images from ibm.com.** The requirement says "Every other link or image is removed". This plan removes all images, including ones hosted on ibm.com. Say if you want ibm.com images kept.
2. **Turning away off-topic requests (decided).** You chose an extra code check on the reply text (Sub-Task 5b) on top of the instructions (Sub-Task 7). It only catches code formatted as code, not every off-topic reply.
3. **Discounts for the wrong account.** This plan refuses a discount on someone else's account without asking the manager, since a discount is allowed only on the verified customer's own deal. Say if a manager should be asked in that case too.
