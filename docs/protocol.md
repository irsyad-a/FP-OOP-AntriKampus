# AntriKampus — Communication Protocol

| Information | Details |
| --- | --- |
| Product name | AntriKampus |
| Document type | Communication Protocol Specification |
| Version | 1.1 |
| Status | Revised contract — pending team review and regression testing |
| Original date | 15 December 2026 |
| Revision date | 18 December 2026 |
---

## 1. Purpose and Scope

AntriKampus uses TCP socket communication to exchange JSON requests and responses between its desktop client and central queue server.

The specification covers:

1. Network configuration, connection lifecycle, and message boundaries.
2. Request and response structure and field types.
3. The six commands supported by the server.
4. Authorization, public information, and staff-only information.
5. Input validation, error codes, and deterministic error precedence.
6. Ticket states, FIFO ordering, and concurrent access.
7. Client and server connection failure behavior.
8. Examples and the requirements and tests associated with the contract.

The Student Dashboard and Public Queue Display share the same public queue contract. The Public Queue Display has no separate protocol role or command.

---

## 2. Communication Principles

- The server is the authoritative source of ticket numbers, queue order, ticket status, and estimated waiting time.
- Clients never read from or write directly to the server's SQLite database.
- Each connection carries one request and one response. A subsequent operation uses a new connection.
- Requests and responses are UTF-8 JSON objects terminated by a newline.
- The server validates command names, required fields, access permissions, and relevant queue business rules.
- The server returns a structured result for a complete request if communication and processing allow a response to be sent.
- Requests that modify queue state are protected against conflicting concurrent operations within the intended single-server architecture.
- Public responses never contain student names. Names are returned only in the relevant authorized staff responses.
- A successful response confirms the server reported a successful operation. Failure to receive a response is not necessarily proof that a modifying operation failed.
- A connection indicator represents a recent communication attempt, not a persistent authenticated connection.

---

## 3. Connection Specification

### 3.1 Network Configuration

| Parameter | Value / Rule |
| --- | --- |
| Transport | TCP, with an IPv4 listening socket in QueueServer |
| Message encoding | UTF-8 |
| Message format | One JSON object |
| Delimiter | LF / newline (`\n`, byte `0x0A`) |
| Default server bind address | `0.0.0.0` |
| Default port | `5050` |
| Default client host | `127.0.0.1` for same-device operation |
| Remote client host | Private LAN IP address of the server device |
| Maximum request payload | 4096 bytes before the LF delimiter |
| Maximum accepted client response payload | 1,048,576 bytes (1 MiB) before the LF delimiter |
| Default client socket timeout | 5 seconds |
| Default accepted server socket timeout | 5 seconds |
| Connection pattern | One request–response exchange per connection |

The server entry point obtains the staff PIN from the `ANTRIKAMPUS_STAFF_PIN` environment variable. Host, port, and accepted-socket timeout are configurable through the QueueServer constructor; the current `run_server.py` uses their defaults rather than exposing command-line options.

The client entry point supports `--host`, `--port`, `--timeout`, and `--preview`. Port values must be between 1 and 65535, and the timeout must be positive. Preview mode creates the GUI without a socket client and is not a protocol test.

The 1 MiB response limit is enforced by QueueClient. The supplied server does not have a corresponding server-side response-size cap or queue-pagination command.

### 3.2 Message Framing

TCP delivers a stream of bytes, not individual messages. A single `recv()` call may return part of a message, one complete message, or bytes extending beyond a message boundary. A receiver must therefore accumulate bytes until it finds the LF delimiter.

Each exchange follows this representation:

```text
JSON payload + one LF byte
```

For example, the logical request object:

```json
{"cmd":"PING"}
```

is transmitted as these bytes (escaped notation):

```text
{"cmd":"PING"}\n
```

The final `\n` above denotes the actual LF delimiter, not a literal backslash followed by the letter n. Newline characters inside a JSON string must be escaped normally by the JSON encoder.

**Server framing rules:**

- Accumulate received bytes until LF, a disconnect, timeout, or an oversized payload is detected.
- Count bytes before LF; the delimiter itself is excluded from the 4096-byte limit.
- Accept a payload of exactly 4096 bytes before LF if the JSON and command are otherwise valid.
- Reject a payload exceeding the limit with `REQUEST_TOO_LARGE` if the response can still be delivered.
- If the client disconnects before providing a complete frame and the size limit has not already been exceeded, do not dispatch the incomplete request.
- Read and process the first complete message only. Additional bytes or messages on the same connection do not form additional supported requests.

**Client framing rules:**

- Encode the request payload as UTF-8, check its byte length, and append LF.
- Accumulate response bytes until LF and enforce the 1 MiB response limit.
- Reject an incomplete response when the connection closes before LF.
- Decode the first completed response object and close the connection.

The displayed JSON examples in this document omit the final LF for readability. Every actual request and response must be framed with LF.

### 3.3 One-Request Connection Lifecycle

```mermaid
sequenceDiagram
    participant C as QueueClient
    participant S as QueueServer
    participant M as QueueManager

    C->>S: Open TCP connection
    C->>S: Send JSON request + LF
    S->>S: Read frame, decode and validate
    alt Business operation required
        S->>M: Execute validated operation
        M-->>S: Result or business error
    else PING
        S->>S: Prepare PONG response
    end
    S-->>C: JSON response + LF
    S->>S: Close accepted socket
    C->>C: Validate response and close client socket
```

For a rejected request, the response may be a structured JSON error instead of a successful result. A timeout, malformed/incomplete connection, or interrupted exchange may end without a deliverable response.

### 3.4 Timeout, Connection Failure, and Recovery

QueueClient uses the configured timeout when opening a connection and communicating through the socket. QueueServer applies its client timeout to each accepted socket. The initial value for both is five seconds.

These values are socket operation timeouts, not a guaranteed upper bound on the total end-to-end operation duration. They are distinct from NFR-01's target of at most one second for normal LAN response latency.

| Situation | Expected behavior |
| --- | --- |
| Server unavailable | Client connection attempt fails; the client reports that the server cannot be reached. |
| Server delay / socket timeout | The relevant failed exchange is ended; client receives a connection error if its socket times out. |
| Client disconnects before a complete request arrives | Server does not dispatch the incomplete request and closes the handler, provided the request was not already rejected for oversize data. |
| Client disconnects during or after processing | Server may already have committed a valid request; the response may be lost. Other client connections remain independent. |
| Invalid complete request | Return a structured protocol or validation error where possible. |
| Connection restored | The client may start a new request or use manual Refresh. |

**Uncertain mutation outcome:** TAKE_TICKET, CALL_NEXT, and COMPLETE_TICKET can change persistent data. If the client sends a request and loses the response, it cannot infer whether the server committed the operation. The current contract does not provide request IDs, idempotency keys, or exactly-once execution guarantees. Do not automatically resend a modifying request after an uncertain outcome. Verify the queue or ticket through a fresh read request (or ask staff when the ticket number itself was not received) before deciding whether to retry.

PING is an available diagnostic command. The application does not currently send it automatically when starting the GUI or while idle. Student and display queue views refresh manually; staff operations request a follow-up queue refresh after successful call or completion. An idle client can discover that the server stopped only when a later communication attempt fails.

---

## 4. General Message Format

### 4.1 Request Object

Every request must be a JSON object and include a string field named `cmd`.

```json
{"cmd":"PING"}
```

Command names are case-sensitive uppercase strings using underscore separators where applicable. Additional fields are determined by the selected command.

Missing required fields or required fields of the wrong type result in `INVALID_REQUEST`, except the PIN check for protected operations, which uses `NOT_AUTHORIZED`.

An unrecognized string command, including an empty string, results in `UNKNOWN_COMMAND`. A valid command with an unsupported string role or an invalid ticket-number string has a separate `VALIDATION_ERROR` outcome.

Additional fields not used by a command may be ignored by the current server. Clients should send only the documented fields. No request version field or request ID is required by the current implementation.

### 4.2 Successful Response

Every successful response contains:

- `ok`: boolean `true`.
- The fields specified by that command.

Example:

```json
{"ok":true,"reply":"PONG"}
```

Current successful server responses do not include a generic success-message field. Clients should not require a success `message` value unless a future contract explicitly defines it.

### 4.3 Failed Response

A structured server error contains:

| Field | Type | Meaning |
| --- | --- | --- |
| ok | Boolean | Always false. |
| error | String | Stable machine-readable error code. |
| message | String | Human-readable explanation. |

Example:

```json
{
  "ok": false,
  "error": "NOT_FOUND",
  "message": "Ticket number was not found"
}
```

The code is the stable contract for decision-making. Do not match the text of the message to determine error type. The real server currently uses English error messages; the stub and GUI may use Indonesian wording. Passwords/PINs, query details, tracebacks, and other sensitive internal information must not be exposed as error response details.

A failed socket exchange may provide no JSON error object at all. The client must handle that case separately.

### 4.4 Data Types and Common Structures

| Type | Example | Rule |
| --- | --- | --- |
| String | `"Q0001"` | JSON string, exact case where relevant. |
| Integer | `2` | Whole number, not a numeric string or boolean. |
| Boolean | `true` | JSON true/false; not 1/0. |
| Object | `{"status":"WAITING"}` | JSON object. |
| Array | `[]` | JSON array. |
| Null | `null` | Represents a missing or non-applicable value. |
| Timestamp | `"2026-12-18T09:00:00+07:00"` | Server-generated timezone-aware ISO 8601 string with seconds precision. |

Common public ticket summary:

```json
{"ticket_number":"Q0002","status":"WAITING"}
```

Common staff ticket summary:

```json
{"ticket_number":"Q0002","status":"WAITING","customer_name":"Budi"}
```

The response schema distinguishes between public and staff fields. The database ID and other internal Ticket attributes are not part of the public queue or lookup format.

The following lists establish the exact current successful response fields, in addition to the boolean `ok`.

| Command | Returned fields |
| --- | --- |
| PING | reply |
| TAKE_TICKET | ticket_number, status, created_at |
| GET_QUEUE | current_ticket, waiting_count, waiting_tickets |
| GET_TICKET | ticket_number, status, position, estimated_wait_minutes |
| CALL_NEXT | ticket_number, status, customer_name, called_at |
| COMPLETE_TICKET | ticket_number, status, completed_at |

JSON object member order is not significant. Array order matters for the waiting queue, which follows FIFO.

---

## 5. Command Catalogue

The MVP supports exactly six commands.

| Command | Access | Mutates data? | Purpose |
| --- | --- | --- | --- |
| PING | Public | No | Verify that the server can process a request. |
| TAKE_TICKET | Public | Yes | Create a new waiting ticket. |
| GET_QUEUE | Public or PIN-protected | No | Retrieve the current ticket and waiting queue according to role. |
| GET_TICKET | Public | No | Retrieve ticket status, position, and estimated wait. |
| CALL_NEXT | PIN-protected | Yes | Call the earliest waiting ticket. |
| COMPLETE_TICKET | PIN-protected | Yes | Complete the ticket currently being served. |

For GET_QUEUE, the supported role values are `STUDENT` and `STAFF`. The Public Queue Display uses `STUDENT`, which denotes public access in this contract. There is no DISPLAY role.

---

## 6. Command Specifications

All examples use fictional names, illustrative timestamps, and an example-only staff PIN `demo-test-pin`. For a runnable staff example, use a dedicated test server configured with that example PIN or substitute the PIN from the team's test configuration. This value is not an application default or production credential.

Examples that show different server states are independent illustrative snapshots unless explicitly combined into the lifecycle in Section 11.

### 6.1 PING

**Purpose:** Check whether the server can receive, parse, and process a request.

**Required request fields:**

| Field | Type | Rule |
| --- | --- | --- |
| cmd | String | PING |

Request:

```json
{"cmd":"PING"}
```

Response:

```json
{"ok":true,"reply":"PONG"}
```

**Rules:**

- No PIN or database operation is required.
- No queue state changes.
- A PONG confirms that this request was processed, not that the server will remain available or that all queue/database operations will succeed.
- Common framing and request errors in Section 7 also apply.

### 6.2 TAKE_TICKET

**Purpose:** Create a new queue ticket.

Request:

```json
{"cmd":"TAKE_TICKET","name":"Andi"}
```

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| cmd | String | Yes | TAKE_TICKET |
| name | String | Yes | After trimming leading and trailing whitespace, length must be 1–50 characters. |

Successful response:

```json
{
  "ok": true,
  "ticket_number": "Q0001",
  "status": "WAITING",
  "created_at": "2026-12-18T09:00:00+07:00"
}
```

| Response field | Type | Rule |
| --- | --- | --- |
| ticket_number | String | Unique number allocated by the server. |
| status | String | WAITING for a newly created ticket. |
| created_at | String | Server-created ISO 8601 timestamp. |

**Processing rules:**

1. Require a string name.
2. Trim the name and validate its length using the queue manager.
3. Under the queue manager lock, create a WAITING ticket and store it in SQLite.
4. Allocate the public number from the inserted record's database ID, using Q followed by at least four decimal digits.
5. Return the ticket number, status, and creation timestamp after successful persistence.

Ticket examples include Q0001, Q9999, and Q10000. The server does not append the student name or database ID to the public response. Number allocation is server-side and does not reset automatically on restart or each day.

**Relevant errors:**

| Condition | Error |
| --- | --- |
| Missing or non-string name | INVALID_REQUEST |
| Empty/whitespace-only name, or more than 50 characters after trimming | VALIDATION_ERROR |
| Internal or storage failure that prevents a successful response | SERVER_ERROR if deliverable |

A lost response must not be interpreted as proof that no ticket was stored; refer to Section 3.4.

### 6.3 GET_QUEUE

**Purpose:** Retrieve a snapshot of the current serving ticket and waiting queue. The response fields depend on the requested access role.

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| cmd | String | Yes | GET_QUEUE |
| role | String | Yes | STUDENT or STAFF; exact case. |
| staff_pin | String | Only for STAFF | Must exactly match the configured server PIN. |

#### A. Public Request — Student Dashboard and Public Queue Display

Request:

```json
{"cmd":"GET_QUEUE","role":"STUDENT"}
```

Example response when Q0001 is being served and Q0002/Q0003 are waiting:

```json
{
  "ok": true,
  "current_ticket": {
    "ticket_number": "Q0001",
    "status": "SERVING"
  },
  "waiting_count": 2,
  "waiting_tickets": [
    {"ticket_number":"Q0002","status":"WAITING"},
    {"ticket_number":"Q0003","status":"WAITING"}
  ]
}
```

Both StudentView and DisplayView send precisely this public command with role STUDENT. No staff PIN is required, and the server does not return customer_name. DisplayView presents the returned current ticket number, count, and waiting ticket numbers without exposing any staff-only data.

#### B. Protected Request — Staff Dashboard

Request:

```json
{"cmd":"GET_QUEUE","role":"STAFF","staff_pin":"demo-test-pin"}
```

Example response for the same queue state:

```json
{
  "ok": true,
  "current_ticket": {
    "ticket_number": "Q0001",
    "status": "SERVING",
    "customer_name": "Andi"
  },
  "waiting_count": 2,
  "waiting_tickets": [
    {"ticket_number":"Q0002","status":"WAITING","customer_name":"Budi"},
    {"ticket_number":"Q0003","status":"WAITING","customer_name":"Citra"}
  ]
}
```

#### C. Empty Queue Representation

The following response applies to either role when there is no serving or waiting ticket:

```json
{"ok":true,"current_ticket":null,"waiting_count":0,"waiting_tickets":[]}
```

| Response field | Type | Rule |
| --- | --- | --- |
| current_ticket | Object or null | Summary of the SERVING ticket, or null if none. |
| waiting_count | Integer | Number of WAITING tickets, zero or greater. |
| waiting_tickets | Array of objects | WAITING ticket summaries in FIFO order; empty array if none. |

**Processing rules:**

- Validate the role field as a string before examining its value.
- Reject a string role other than STUDENT or STAFF.
- Validate the PIN for the STAFF role before retrieving or returning staff-only information.
- Obtain the current and waiting records through `QueueManager.get_queue()`, which has no role parameter.
- Project the records into public or staff ticket summaries in QueueServer.
- Return waiting records ordered by creation time and database ID.
- Ensure waiting_count equals the length of waiting_tickets.
- Do not include DONE tickets in the current ticket or waiting list.
- This is a read-only snapshot; viewing a queue does not advance its state.

**Relevant errors:**

| Condition | Error |
| --- | --- |
| Missing or non-string role | INVALID_REQUEST |
| Unrecognized string role (e.g., DISPLAY or ADMIN) | VALIDATION_ERROR |
| STAFF role with missing, non-string, or incorrect PIN | NOT_AUTHORIZED |
| Internal processing/storage failure | SERVER_ERROR if deliverable |

### 6.4 GET_TICKET

**Purpose:** Retrieve one ticket's public status, queue position, and estimated waiting time.

Request:

```json
{"cmd":"GET_TICKET","ticket_number":"Q0003"}
```

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| cmd | String | Yes | GET_TICKET |
| ticket_number | String | Yes | Uppercase Q followed by at least four ASCII decimal digits; full-string match. |

Successful response for a waiting ticket (Q0001 currently SERVING, Q0002 and Q0003 WAITING):

```json
{
  "ok": true,
  "ticket_number": "Q0003",
  "status": "WAITING",
  "position": 2,
  "estimated_wait_minutes": 10
}
```

Successful response when the same ticket is being served (a different queue state):

```json
{
  "ok": true,
  "ticket_number": "Q0003",
  "status": "SERVING",
  "position": 0,
  "estimated_wait_minutes": 0
}
```

Successful response after that ticket is completed:

```json
{
  "ok": true,
  "ticket_number": "Q0003",
  "status": "DONE",
  "position": null,
  "estimated_wait_minutes": null
}
```

| Response field | Type | Rule |
| --- | --- | --- |
| ticket_number | String | The requested ticket number. |
| status | String | WAITING, SERVING, or DONE. |
| position | Integer or null | One-based waiting position; 0 for SERVING; null for DONE. |
| estimated_wait_minutes | Integer or null | Non-negative minutes; 0 for SERVING; null for DONE. |

For a WAITING ticket, the server calculates:

```text
estimated_wait_minutes =
    (position - 1 + serving_count) * average_service_minutes
```

The default average_service_minutes is 5. The serving count is 1 if a ticket is being served, otherwise 0. The estimate is based on a fixed service duration rather than a real-time measurement of service remaining.

The StudentView may trim and uppercase user input before creating the request. The server itself requires the exact uppercase ticket-number format and does not normalize a lowercase or whitespace-padded number.

**Relevant errors:**

| Condition | Error |
| --- | --- |
| Missing or non-string ticket_number | INVALID_REQUEST |
| Malformed ticket-number string | VALIDATION_ERROR |
| Valid-format ticket number not found | NOT_FOUND |
| Internal processing/storage failure | SERVER_ERROR if deliverable |

This command is public, returns no customer_name, and does not require proof of ticket ownership.

### 6.5 CALL_NEXT

**Purpose:** Call the earliest waiting ticket if no ticket is currently being served.

Request:

```json
{"cmd":"CALL_NEXT","staff_pin":"demo-test-pin"}
```

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| cmd | String | Yes | CALL_NEXT |
| staff_pin | String | Yes | Exact configured staff PIN. |

Successful response:

```json
{
  "ok": true,
  "ticket_number": "Q0001",
  "status": "SERVING",
  "customer_name": "Andi",
  "called_at": "2026-12-18T09:05:00+07:00"
}
```

| Response field | Type | Rule |
| --- | --- | --- |
| ticket_number | String | Earliest waiting ticket selected by the server. |
| status | String | SERVING. |
| customer_name | String | Student name, returned following authorization. |
| called_at | String | Server-generated timestamp of the status change. |

**Processing rules:**

1. Validate the staff PIN.
2. Acquire the queue manager lock.
3. Reject the operation if a SERVING ticket already exists.
4. If no ticket is active, select the earliest WAITING ticket.
5. Reject the operation if there is no WAITING ticket.
6. Persist SERVING status and called_at together.
7. Return success after the operation completes.

The client does not supply a selected ticket number for this request. QueueManager is responsible for selecting the next record.

**Error precedence:**

| Order | Condition | Error |
| ---: | --- | --- |
| 1 | Missing, non-string, or incorrect PIN | NOT_AUTHORIZED |
| 2 | A SERVING ticket already exists | ALREADY_SERVING |
| 3 | No SERVING ticket exists and no WAITING ticket remains | QUEUE_EMPTY |
| 4 | Internal processing/storage failure | SERVER_ERROR if deliverable |

Even if the waiting queue is empty, an existing SERVING ticket takes precedence over QUEUE_EMPTY.

### 6.6 COMPLETE_TICKET

**Purpose:** Complete a ticket that is currently being served.

Request:

```json
{"cmd":"COMPLETE_TICKET","staff_pin":"demo-test-pin","ticket_number":"Q0001"}
```

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| cmd | String | Yes | COMPLETE_TICKET |
| staff_pin | String | Yes | Exact configured staff PIN. |
| ticket_number | String | Yes | Ticket number in the specified format. |

Successful response:

```json
{
  "ok": true,
  "ticket_number": "Q0001",
  "status": "DONE",
  "completed_at": "2026-12-18T09:10:00+07:00"
}
```

| Response field | Type | Rule |
| --- | --- | --- |
| ticket_number | String | The completed ticket number. |
| status | String | DONE. |
| completed_at | String | Server-generated completion timestamp. |

The current success response for COMPLETE_TICKET does not contain customer_name, even though the request is protected.

**Processing rules:**

1. Validate the staff PIN.
2. Require a string ticket_number and validate its format.
3. Under the queue manager lock, locate the ticket.
4. Check the current status of the referenced record.
5. If it is not SERVING, distinguish between no active ticket and another active ticket.
6. If the referenced ticket is SERVING, update status to DONE and persist completed_at.
7. Return a success response.

Completion does not automatically promote the next WAITING ticket. A new CALL_NEXT request is required.

**Deterministic error precedence:**

After the request envelope and command are recognized, evaluate the following order.

| Order | Condition | Error |
| ---: | --- | --- |
| 1 | Missing, non-string, or incorrect staff PIN | NOT_AUTHORIZED |
| 2 | Missing or non-string ticket_number | INVALID_REQUEST |
| 3 | Ticket-number string is malformed | VALIDATION_ERROR |
| 4 | Valid-format ticket is not found | NOT_FOUND |
| 5 | Ticket exists but is not SERVING, and no SERVING ticket exists | NO_ACTIVE_TICKET |
| 6 | Ticket exists but is not SERVING, and another SERVING ticket exists | INVALID_STATUS |
| 7 | Ticket is SERVING | Complete it; return success if processing succeeds. |

An unexpected processing or storage failure can cause SERVER_ERROR if a response is deliverable. Invalid operation attempts do not change the ticket. A communication failure or internal error observed after a commit does not establish that the transaction was rolled back.

```mermaid
flowchart TD
    A["Recognized COMPLETE_TICKET request"] --> B{"PIN valid?"}
    B -- No --> E1["NOT_AUTHORIZED"]
    B -- Yes --> C{"ticket_number is a string?"}
    C -- No --> E2["INVALID_REQUEST"]
    C -- Yes --> D{"Ticket format valid?"}
    D -- No --> E3["VALIDATION_ERROR"]
    D -- Yes --> E{"Ticket exists?"}
    E -- No --> E4["NOT_FOUND"]
    E -- Yes --> F{"Ticket is SERVING?"}
    F -- Yes --> OK["Update to DONE and return success if persisted"]
    F -- No --> G{"Any SERVING ticket exists?"}
    G -- No --> E5["NO_ACTIVE_TICKET"]
    G -- Yes --> E6["INVALID_STATUS"]
```

This order resolves the ambiguity in the original protocol and matches the current real QueueServer and QueueManager. In particular, completing a DONE ticket when no ticket is active gives NO_ACTIVE_TICKET; completing it while another ticket is active gives INVALID_STATUS.

---

## 7. Error Codes and Failure Format

### 7.1 Structured Server Error Codes

| Code | Trigger | Suggested client behavior |
| --- | --- | --- |
| INVALID_JSON | Payload cannot be decoded as supported UTF-8 JSON (including a failed JSON parse). | Report that the request is invalid; verify encoding/format. |
| INVALID_REQUEST | JSON is not an object, cmd is missing or non-string, or another required non-PIN field is missing/non-string. | Correct the request structure. |
| UNKNOWN_COMMAND | String cmd is not one of the six supported commands. | Use a documented command. |
| VALIDATION_ERROR | String input does not satisfy business validation, including invalid role, invalid name length, or invalid ticket format. | Correct the input. |
| NOT_FOUND | Valid-format ticket number is not present. | Check the ticket number. |
| NOT_AUTHORIZED | Protected request has an absent, non-string, or incorrect PIN. | Verify the PIN; do not display unauthorized private data. |
| QUEUE_EMPTY | No ticket is waiting and no ticket is being served during CALL_NEXT. | Show that the waiting queue is empty. |
| ALREADY_SERVING | CALL_NEXT is attempted while a SERVING ticket exists. | Complete the current service first. |
| NO_ACTIVE_TICKET | COMPLETE_TICKET references an existing non-SERVING ticket and no active ticket exists. | Refresh and inspect the queue state. |
| INVALID_STATUS | COMPLETE_TICKET references an existing non-SERVING ticket while another ticket is active. | Refresh and use the correct active ticket. |
| REQUEST_TOO_LARGE | Request payload exceeds 4096 bytes before its terminator. | Reduce request size. |
| SERVER_ERROR | Unexpected server processing or database failure. | Show general feedback; verify state before retrying a mutation; inspect server logs for debugging. |

Example of a rejected staff request:

```json
{
  "ok": false,
  "error": "NOT_AUTHORIZED",
  "message": "Staff PIN is invalid"
}
```

All complete requests must first satisfy framing, JSON parsing, object, and command checks before command-specific validation occurs. If sending the response is impossible, a JSON error may not reach the client.

### 7.2 Local Client Exceptions and Connection Errors

Client-side Python exceptions are not additional wire error codes.

| Exception/result | Meaning |
| --- | --- |
| ClientConnectionError | Client socket connection, send, receive, or timeout failure. |
| ClientProtocolError | Request is not a valid client dictionary/command, serialization fails, request is oversized, response is oversized or incomplete, response cannot be decoded, or response envelope is invalid. |
| QueueClientError | Base class for the two client error types. |
| Response dictionary with ok=false | Server processed the request sufficiently to return a structured rejection/error. |

QueueClient validates that a response is a dictionary and that ok has the actual boolean type. For that dictionary, the view is responsible for using the relevant command-specific fields. The supplied QueueClient does not perform complete schema validation for every command response or require all error fields.

The views generally catch worker exceptions and provide generic failure feedback. Some protocol exceptions may therefore be shown as connection errors in the present UI. This is a GUI handling limitation, not another wire-level error code.

---

## 8. Input and Response Validation Rules

Server-side validation is authoritative. GUI input checks improve usability but do not replace the server's checks.

| Field | Contract | On invalid request |
| --- | --- | --- |
| cmd | Required string; case-sensitive supported value. | INVALID_REQUEST for missing/wrong type; UNKNOWN_COMMAND for unsupported string. |
| name | Required string; trim leading/trailing whitespace; 1–50 characters after trim. | INVALID_REQUEST for missing/wrong type; VALIDATION_ERROR for invalid length. |
| role | Required string for GET_QUEUE; STUDENT or STAFF. | INVALID_REQUEST for missing/wrong type; VALIDATION_ERROR for unsupported string. |
| staff_pin | Required string for protected requests; exact server value. | NOT_AUTHORIZED for missing/wrong type/nonmatching value. |
| ticket_number | Required string for GET_TICKET and COMPLETE_TICKET; pattern `Q[0-9]{4,}`, full match. | INVALID_REQUEST for missing/wrong type; VALIDATION_ERROR for invalid format, then NOT_FOUND for absent record. |
| current_ticket | Object in role-appropriate shape or null. | Response validation; not a request field. |
| waiting_tickets | Array of role-appropriate objects; may be empty. | Response validation. |
| waiting_count | Non-negative integer equal to array length. | Response validation. |
| position | Positive integer for WAITING, 0 for SERVING, null for DONE. | Response validation. |
| estimated_wait_minutes | Non-negative integer for WAITING, 0 for SERVING, null for DONE. | Response validation. |
| ok | Boolean true or false. | ClientProtocolError if absent or not a true boolean type. |

Validation examples:

| Request (JSON object; LF added when sent) | Expected server error or behavior |
| --- | --- |
| `{"cmd":5}` | INVALID_REQUEST |
| `{"cmd":"ping"}` | UNKNOWN_COMMAND |
| `{"cmd":"TAKE_TICKET","name":5}` | INVALID_REQUEST |
| `{"cmd":"TAKE_TICKET","name":"   "}` | VALIDATION_ERROR |
| `{"cmd":"GET_QUEUE","role":5}` | INVALID_REQUEST |
| `{"cmd":"GET_QUEUE","role":"DISPLAY"}` | VALIDATION_ERROR |
| `{"cmd":"GET_QUEUE","role":"STAFF"}` | NOT_AUTHORIZED |
| `{"cmd":"GET_TICKET","ticket_number":"q0001"}` | VALIDATION_ERROR |
| `{"cmd":"GET_TICKET","ticket_number":"Q1"}` | VALIDATION_ERROR |
| `{"cmd":"GET_TICKET","ticket_number":"Q9999"}` (if not present) | NOT_FOUND |
| `{"cmd":"COMPLETE_TICKET","staff_pin":5}` | NOT_AUTHORIZED before testing ticket_number |

QueueClient refuses malformed request envelopes such as a missing cmd even before opening a socket. Tests for server-side handling of such requests should use raw TCP or another controlled request sender rather than assuming QueueClient will transmit every invalid object.

The client encoder uses `allow_nan=False` and UTF-8 JSON. The contract requires standard JSON; the default Python JSON decoders in the current implementation do not explicitly reject every non-standard numeric constant or enforce a full command schema. Tests should distinguish the intended JSON contract from parser-specific permissive behavior.

---

## 9. Ticket State and Queue Consistency Rules

### 9.1 Allowed Status Transitions

```text
TAKE_TICKET                 CALL_NEXT                     COMPLETE_TICKET
(no ticket) -------------> WAITING --------------------> SERVING -----------------> DONE
```

Only successful TAKE_TICKET creates a record. A successful CALL_NEXT transitions the earliest WAITING ticket to SERVING; a successful COMPLETE_TICKET transitions the specified SERVING ticket to DONE.

DONE records remain in the database and can be retrieved through GET_TICKET. They do not appear in the active/waiting queue returned by GET_QUEUE.

### 9.2 FIFO Order

- WAITING tickets are ordered by recorded created_at followed by the internal database ID to break ties.
- The server picks the earliest WAITING ticket; clients do not choose an arbitrary waiting ticket to serve.
- The public and staff waiting arrays have the same ticket ordering when retrieved from the same unchanging queue state.
- Responses from separate requests are snapshots; differences can legitimately occur if another client modifies the queue between those requests.

### 9.3 Single Active Ticket

The MVP has one service counter and permits at most one SERVING ticket.

CALL_NEXT first checks for an already active ticket, even when no waiting tickets remain. COMPLETE_TICKET does not call a successor, so the counter may have no SERVING ticket while waiting tickets still exist.

### 9.4 Concurrent Requests and Persistence

The server handles incoming connections in separate threads. A single shared QueueManager protects queue creation, calling, completion, position calculation, and queue snapshot reads with application-level synchronization where appropriate.

SQLiteQueueRepository uses managed database connections, transactions, and a uniqueness constraint on ticket_number. The CALL_NEXT check, selection, and status update are serialized under the QueueManager lock; those queries are not all one SQLite transaction. The database's status constraint limits state values, while the manager enforces valid transitions and the single active ticket rule.

Under the intended single-server architecture:

- Concurrent successful creation requests must receive different ticket numbers.
- When several CALL_NEXT requests compete while the counter is idle and the queue is waiting, at most one may succeed before a completion occurs.
- After a successful completion, repeated completion of that ticket is rejected.
- Reopening the same database after normal shutdown preserves database records and the ticket sequence.

These are required invariants and regression-test targets, not a promise of multi-process synchronization or proof that every concurrency test has passed.

---

## 10. Access Control, Privacy, and Security

### 10.1 Staff PIN

- The actual staff PIN is loaded by the server entry point from `ANTRIKAMPUS_STAFF_PIN`.
- The server requires a nonempty configured PIN at startup.
- Every protected request carries the PIN as a JSON string; there is no separate LOGIN command, token, or persistent staff session.
- The server uses `hmac.compare_digest` to compare the supplied PIN with the configured value.
- PIN comparison is exact, not case-insensitive and not a numeric comparison.
- Real credentials must not be embedded in the client source code, returned in responses, exposed in logs, or committed to version control.
- A dedicated test PIN may be used only in the controlled test environment; the example values in this document are not secrets or default credentials.

### 10.2 Student Information and Response Projections

| Operation | Customer name returned? |
| --- | --- |
| PING | No |
| TAKE_TICKET | No |
| GET_QUEUE / STUDENT (including DisplayView) | No |
| GET_QUEUE / STAFF with valid PIN | Yes, when current or waiting ticket summaries contain records. |
| GET_TICKET | No |
| CALL_NEXT with valid PIN | Yes, for the called ticket. |
| COMPLETE_TICKET with valid PIN | No |
| Rejected/unauthorized requests | No |

The current server explicitly constructs public and staff response projections rather than serializing the entire Ticket object. The Public Queue Display receives only the public projection.

Ticket-number lookup is public. The application has no individual student authentication or ownership-based lookup authorization, so confidentiality depends on limiting public response fields, not on preventing anyone who knows a valid ticket number from querying it.

### 10.3 Prototype Security Limitations

TCP communication is not encrypted by TLS. A user on the network could potentially observe traffic, including a staff PIN. The masked UI input protects against casual observation of the screen, not network interception.

The prototype is intended for testing and academic demonstration on a trusted local network. Do not expose the server directly to the public internet or use real student records or production credentials for the demonstration. The PIN mechanism is a basic shared authorization control; cryptographic transport, individual accounts, and advanced authentication are outside the MVP.

---

## 11. Complete Example Message Exchange

The following is an illustrative successful lifecycle starting with an empty database. Actual ticket numbers and timestamp values depend on the server state; never assume a previously used database will restart at Q0001. Every row in the exchange is a separate TCP connection and includes a trailing LF on the wire.

### Step 1 — Check Server Availability

Request:

```json
{"cmd":"PING"}
```

Response:

```json
{"ok":true,"reply":"PONG"}
```

### Step 2 — Two Students Obtain Tickets

Student A request:

```json
{"cmd":"TAKE_TICKET","name":"Andi"}
```

Response:

```json
{"ok":true,"ticket_number":"Q0001","status":"WAITING","created_at":"2026-12-18T09:00:00+07:00"}
```

Student B request:

```json
{"cmd":"TAKE_TICKET","name":"Budi"}
```

Response:

```json
{"ok":true,"ticket_number":"Q0002","status":"WAITING","created_at":"2026-12-18T09:01:00+07:00"}
```

### Step 3 — Student or Public Display Refreshes the Queue

Request:

```json
{"cmd":"GET_QUEUE","role":"STUDENT"}
```

Response:

```json
{
  "ok": true,
  "current_ticket": null,
  "waiting_count": 2,
  "waiting_tickets": [
    {"ticket_number":"Q0001","status":"WAITING"},
    {"ticket_number":"Q0002","status":"WAITING"}
  ]
}
```

### Step 4 — Staff Calls the Earliest Ticket

Request:

```json
{"cmd":"CALL_NEXT","staff_pin":"demo-test-pin"}
```

Response:

```json
{"ok":true,"ticket_number":"Q0001","status":"SERVING","customer_name":"Andi","called_at":"2026-12-18T09:05:00+07:00"}
```

### Step 5 — Student B Checks Their Ticket

Request:

```json
{"cmd":"GET_TICKET","ticket_number":"Q0002"}
```

Response:

```json
{"ok":true,"ticket_number":"Q0002","status":"WAITING","position":1,"estimated_wait_minutes":5}
```

There is one active ticket and Q0002 is the first waiting ticket: (1 − 1 + 1) × 5 = 5 minutes.

### Step 6 — Staff Refreshes the Authorized Queue

Request:

```json
{"cmd":"GET_QUEUE","role":"STAFF","staff_pin":"demo-test-pin"}
```

Response:

```json
{
  "ok": true,
  "current_ticket": {"ticket_number":"Q0001","status":"SERVING","customer_name":"Andi"},
  "waiting_count": 1,
  "waiting_tickets": [
    {"ticket_number":"Q0002","status":"WAITING","customer_name":"Budi"}
  ]
}
```

### Step 7 — Staff Completes the Active Ticket

Request:

```json
{"cmd":"COMPLETE_TICKET","staff_pin":"demo-test-pin","ticket_number":"Q0001"}
```

Response:

```json
{"ok":true,"ticket_number":"Q0001","status":"DONE","completed_at":"2026-12-18T09:10:00+07:00"}
```

### Step 8 — Verify Updated State

Public display refresh request:

```json
{"cmd":"GET_QUEUE","role":"STUDENT"}
```

Response:

```json
{
  "ok": true,
  "current_ticket": null,
  "waiting_count": 1,
  "waiting_tickets": [{"ticket_number":"Q0002","status":"WAITING"}]
}
```

Student A verifies their completed ticket:

```json
{"cmd":"GET_TICKET","ticket_number":"Q0001"}
```

Response:

```json
{"ok":true,"ticket_number":"Q0001","status":"DONE","position":null,"estimated_wait_minutes":null}
```

An additional CALL_NEXT request with a valid PIN is needed to start service for Q0002. This example demonstrates the intended protocol sequence; it is not a captured test log.

---

**End of Document — AntriKampus Communication Protocol v1.1**
