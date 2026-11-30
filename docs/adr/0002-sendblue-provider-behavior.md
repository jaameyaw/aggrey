# 0002. Sendblue provider behavior (M7 step 1)

- **Status:** Accepted — 2026-11-29 (findings from Sendblue's public docs; items under "Still to confirm" are open)
- **Deciders:** Project owner
- **Roadmap:** M7 step 1; informs N-03, N-11, N-19, N-21, N-24, N-37

## Context

Roadmap M7 says to verify Sendblue's behavior against its current documentation before
writing the adapter, and to record what was found. These notes come from
[docs.sendblue.com](https://docs.sendblue.com) as read on 2026-11-29: API v2 overview,
Credentials, Sending messages, Receiving messages, Webhooks, Limits & Queues, Sandboxes,
Security & Compliance, and FAQ. Docs change; re-check anything surprising against them.

## Findings

### Account (N-03)

- A free Sendblue account exists. Its one line is listed by `GET /api/lines`; the number is
  `SENDBLUE_FROM_NUMBER` in `backend/.env`.
- **Free shared-line plans only deliver texts from verified contacts.** A contact is added
  in the dashboard or with `sendblue add-contact +1...`, then texts the number once. So the
  free plan is for building and testing only. `from_number` is required on free plans.
- **The pilot uses the AI Agent plan** (inbound-first): 1,000 new inbound contacts per line
  per day, unlimited replies while a contact's 24-hour window is open (it reopens each time
  they text), and 200 contacts per line per day for messages sent first after 24 hours.
  AI Agent numbers can't create group chats.
- "Before the first reply" limits (no links, 300 characters, 6 messages) apply only to
  outbound-first messaging. Students always text first, so they don't affect Aggrey.
- Follow-up limit: 150 consecutive outbound messages per line without a reply. Not a
  concern for a reply-only bot.

### Authentication

- Every API call sends two headers: `sb-api-key-id` and `sb-api-secret-key`
  (`x-sb-...` variants are also accepted). Values come from the dashboard or
  `sendblue show-keys`. Sendblue rejects calls from browsers; backend only.
- Base URL: `https://api.sendblue.com`.

### Receiving messages (webhook)

- Webhooks are set per account in the dashboard (Developer → Webhooks) or with
  `POST /api/account/webhooks`. Type `receive` is for inbound messages. URLs must be HTTPS.
- **Secret:** we choose it (Sendblue doesn't issue one) and set it on the webhook, per
  webhook or as a `globalSecret`. Sendblue sends it back in the **`sb-signing-secret`**
  header on every request. It is a shared secret sent as-is, not an HMAC signature, so
  compare it in constant time. Ours is `SENDBLUE_WEBHOOK_SECRET` in `backend/.env`.
- **Body fields Aggrey uses:**

  | Field | Meaning |
  | --- | --- |
  | `content` | Message text. Can be empty for a picture-only text. |
  | `number` | The student's identifier: an E.164 phone number, **or an Apple Account email** for some iMessage senders. Reply to it exactly as given. |
  | `message_handle` | Sendblue's message ID. Deduplicate on it. |
  | `is_outbound` | `false` for a student's text. Ignore `true`. |
  | `status` | `RECEIVED` for inbound messages. |
  | `group_id` | Empty for one-to-one chats. Non-empty means a group chat: ignore it (owner, 2026-11-29). |
  | `media_url` | A picture or file link. A text with media and no `content` gets the help reply (owner, 2026-11-29). |
  | `opted_out` | `true` if the contact has opted out. |
  | `service` | `iMessage`, `SMS`, or `RCS`. |
  | `sendblue_number` / `to_number` | Our number that received it. |

  Other fields (`accountEmail`, `date_sent`, `participants`, `reply_to`, and so on) are not
  needed. Treat unknown fields as allowed: Sendblue adds fields over time.
- **Timeout and retries:** Sendblue waits **45 seconds** for a 2xx response. It retries up
  to **3 times** on a 5xx response or no response. Return 2xx quickly and deduplicate on
  `message_handle`. Returning `410 Gone` makes Sendblue delete the webhook; never return it.
- No delivery-error log exists on Sendblue's side yet ("coming soon"), so log failures on
  ours.

### Sending replies

- `POST /api/send-message` with JSON `{"number": ..., "content": ..., "from_number": ...}`.
  `from_number` is required on the free plan; keep it set on every plan so a student always
  sees the same number.
- Response: `{"status": "OK", ...}` on success, with a `message_handle`, or
  `{"status": "ERROR", "error_code": ..., "message": ...}`.
- **Status meanings:** `QUEUED`, `PENDING`, `SENT`, `DELIVERED`, `ERROR`, `DECLINED`.
  `DECLINED` returns HTTP 400 with an `error_key` to branch on; `error_reason` is for
  display only.
- HTTP 429 means request-rate limiting. Limit: 10 messages per second per line.
- **Length:** a message must be under **18,996 characters**. No separate SMS limit is
  stated. Aggrey's longest reply is a few hundred characters, so the N-19 split rule should
  rarely, if ever, trigger. Check a long lunch reply on an Android phone in the tunnel test.
- **SMS fallback:** automatic when the student has no iMessage, at no extra cost, and it
  can't be turned off. `service` and `was_downgraded` show it happened.
- Status updates for sent messages go to a per-message `status_callback` URL or an
  `outbound` webhook. Aggrey doesn't need either for the MVP.

### Opt-out keywords (N-11)

- Sendblue's built-in opt-out words: `stop`, `unsubscribe`, `cancel`, `opt out`, `revoke`,
  `end`, `quit`. `start` opts back in. HELP is not listed. Custom phrases need support.
- Aggrey matches this list and sends nothing to these words; "help" gets Aggrey's help
  reply (spec 3.5 and 7.8, changed 2026-11-29).

### Sandboxes

- Sendblue "sandboxes" are cloud Linux machines for AI agents, not a test mode for
  messaging. They aren't useful for Aggrey. Test with the free account and a local tunnel.

## Still to confirm

1. With Sendblue support: does Sendblue text its own reply to STOP and START, does it
   answer HELP, and does it still forward these messages to the webhook? (N-11)
2. In the tunnel test: the SMS length behavior for a long reply, and whether split
   messages arrive in order (N-19).
3. In the tunnel test: the exact header casing and body Sendblue sends, saved (with the
   phone number replaced by a 555 number) as a test fixture.

## Consequences

- The adapter checks `sb-signing-secret`, ignores outbound echoes and group chats,
  deduplicates on `message_handle`, and replies to `number` as given.
- The 45-second timeout means a sleeping free Render instance may miss messages; this
  supports paying for an always-on instance (N-24).
- Usage logs hash `number` with `USAGE_HASH_SALT` (N-37). They never hold the raw number
  or the message text.
