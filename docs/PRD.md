# AntriKampus — Product Requirements Document (PRD)
# AntriKampus — Product Requirements Document (PRD)

| Information | Details |
| --- | --- |
| Product name | AntriKampus |
| Document type | Product Requirements Document (PRD) |
| Version | 1.1 |
| Status | Revised draft — pending team review and acceptance testing |
| Original date | 15 December 2026 |
| Revision date | 18 December 2026 |

---

## 1. Product Overview

AntriKampus is a simple digital queue management application for campus administrative services. Students can obtain queue tickets, view public queue information, and check the status of their tickets. Service staff can view the queue, call the next student, and complete the current service. A dedicated public Queue Display presents the current ticket and waiting queue without exposing student names.

The application uses a **client–server architecture**. The server controls the queue, validates requests, applies business rules, and manages persistent data. Desktop clients communicate with the server through TCP sockets using JSON messages. Queue records are stored in a server-side SQLite database.

### 1.1 Problem Statement

A manually managed queue may present several problems:

1. Students may need to ask staff directly for queue information.
2. Students may not know which ticket is being served or how far they are from the front of the queue.
3. Staff may need to provide the same queue information repeatedly.
4. Manual records may lead to skipped numbers, inconsistent service order, or difficulty retrieving previous records.
5. Queue information may become inconsistent when multiple users rely on separate records.

### 1.2 Proposed Solution

AntriKampus provides one central server for queue management. Students and service staff use their respective views in the desktop client. A public display view provides read-only queue information for people waiting for service.

The server receives each request, validates it, performs the required queue operation, and returns the result to the client. By maintaining a single source of queue data, the system allows multiple clients to retrieve consistent information from the same server.

---

## 2. Product Objectives

The objectives of AntriKampus are to:

1. Allow students to obtain a queue ticket through a desktop application.
2. Provide information about the ticket currently being served and the waiting queue.
3. Allow students to check ticket status, queue position, and estimated waiting time.
4. Help service staff call the next ticket and complete the current service.
5. Provide a dedicated, read-only public queue display.
6. Store queue records persistently so that data remains available after a normal server restart.
7. Demonstrate object-oriented programming (OOP), graphical user interfaces (GUI), TCP socket communication, JSON, database connectivity, and multithreading in an integrated application.

---

## 3. Target Users

### 3.1 Students

Students are users who need campus administrative services.

**User needs:**

- Obtain a queue ticket by entering a name.
- View the ticket currently being served.
- View the number and list of waiting tickets.
- Check the status of a ticket using its ticket number.
- View queue position and an estimated waiting time.

### 3.2 Service Staff

Service staff manage the queue and the service process.

**User needs:**

- Access protected staff operations using a PIN.
- View waiting tickets together with student names.
- View the ticket and student currently being served.
- Call the next waiting ticket.
- Complete the current service.

### 3.3 Public Queue Display Viewers

Public display viewers include students and other people monitoring the queue.

**User needs:**

- Identify the ticket currently being served.
- View the number of waiting tickets.
- View the waiting ticket numbers in queue order.
- Refresh the public information without entering a staff PIN.

The Queue Display is a read-only view, not a third authenticated user role. It retrieves the same public queue information available to students.

---

## 4. Product Scope

### 4.1 In-Scope Features

| ID | Feature | Description |
| --- | --- | --- |
| F01 | Take Queue Ticket | A student enters a name and obtains a newly generated queue ticket. |
| F02 | Queue Dashboard | Displays the current ticket and waiting queue information. |
| F03 | Check Ticket | Retrieves the status of a ticket using its ticket number. |
| F04 | Queue Position | Displays the position of a waiting ticket. |
| F05 | Estimated Waiting Time | Displays a simple estimated waiting time based on the queue state. |
| F06 | Call Next | Allows authorized staff to call the earliest waiting ticket. |
| F07 | Complete Ticket | Allows authorized staff to complete the ticket currently being served. |
| F08 | Refresh Queue | Retrieves the latest queue information from the server when requested by the user. |
| F09 | Data Persistence | Stores queue records and status changes in SQLite. |
| F10 | Connection Handling | Provides understandable feedback when communication with the server fails. |
| F11 | Multi-client Support | Allows multiple clients to access the same server. |
| F12 | Public Queue Display | Provides a dedicated, read-only display of the current ticket, waiting count, and waiting ticket numbers without student names. |

F12 uses the existing public queue retrieval functionality defined in FR-02. It does not require a new network command or authorization role.

### 4.2 Out-of-Scope Features

The first version does not include:

- Student account registration or login.
- Multiple service categories or service counters.
- Automatic or periodic queue refresh and real-time push notifications.
- Automatic daily ticket-number reset.
- Ticket cancellation, rescheduling, or priority queues.
- Notifications through WhatsApp, SMS, or email.
- Service payments.
- Android or iOS applications.
- Cloud deployment or public hosting of the server.
- Integration with campus academic information systems.
- AI-based recommendations or waiting-time prediction.
- Production-grade authentication or encrypted TCP communication.

These limits keep the minimum viable product (MVP) manageable and allow the team to focus on its core functionality.

---

## 5. Functional Requirements

### FR-01 — Obtain a Queue Ticket

**Actor:** Student.

The system shall allow a student to obtain a queue ticket by entering a name.

**Main flow:**

1. The student opens the Student Dashboard.
2. The student enters a name and selects the **Ambil Nomor** (Take Ticket) button.
3. The client sends a ticket creation request to the server.
4. The server validates the name and creates a new ticket.
5. The server stores the ticket in SQLite.
6. The server returns the ticket number and status after successful storage.
7. The client displays the new ticket number and status and makes the number available for ticket lookup.

**Acceptance criteria:**

- A name is required and cannot consist only of whitespace.
- After trimming leading and trailing whitespace, the name must contain between 1 and 50 characters.
- The ticket number is generated by the server, not by the client.
- Each successfully created ticket has a unique number and the initial status `WAITING`.
- The client displays a newly created ticket as successful only after receiving a successful server response.
- If storage fails before the operation is committed, the server must not claim that the ticket was created successfully.
- If the response is lost after the request was sent, the client must not assume that the ticket was either created or rolled back; the outcome may be unknown (see FR-07).

### FR-02 — View Queue Information

**Actors:** Student, Service Staff, Public Queue Display Viewer.

The system shall display queue information retrieved from the server.

**Public information (Student Dashboard and Queue Display):**

- Ticket number currently being served, if any.
- Number of tickets waiting.
- List of waiting ticket numbers in FIFO order.
- No student names.

**Staff information:**

- Ticket number and student name currently being served, if any.
- List of waiting ticket numbers and student names.
- Number of tickets waiting.

**Acceptance criteria:**

- Queue information comes from the server rather than from a separate client-side database.
- Waiting tickets are returned in FIFO order.
- The waiting count corresponds to the number of waiting tickets.
- An empty queue and the absence of a currently served ticket can be represented.
- Each view provides a manual **Refresh** action for obtaining the current queue information.
- The server returns staff-only information only after validating the staff PIN.
- The dedicated Queue Display is read-only: it presents public queue information and does not create, call, or complete tickets.
- The Queue Display uses the same public information access as the Student Dashboard; a separate staff PIN is not required.
- Information represents the most recent successful retrieval, not necessarily the continuously changing current server state.

### FR-03 — Check Ticket Status and Queue Position

**Actor:** Student.

The system shall allow a student to enter a ticket number and view information about that ticket.

**Displayed information:**

- The ticket number being checked.
- Ticket status.
- Queue position, when applicable.
- Estimated waiting time, when applicable.

**Acceptance criteria:**

- The number must follow the ticket-number format defined in Section 6.2.
- An invalid ticket-number format or a ticket that does not exist must produce understandable feedback.
- The public ticket lookup must not expose student names.
- For a `WAITING` ticket, the position is one-based within the waiting queue (the earliest waiting ticket is position 1).
- For a `SERVING` ticket, the position and estimated waiting time are both 0.
- For a `DONE` ticket, position and estimated waiting time are not applicable and may be displayed as a dash.
- The server calculates the position and estimated waiting time according to Section 6.6; the client displays the returned result.

### FR-04 — Call the Next Ticket

**Actor:** Service Staff.

The system shall allow authorized service staff to call the earliest ticket with status `WAITING`.

**Main flow:**

1. The staff member requests to call the next ticket.
2. The server validates the staff PIN.
3. The server checks whether a ticket is already being served.
4. If a ticket is being served, the request is rejected.
5. Otherwise, the server selects the earliest waiting ticket.
6. The server changes its status to `SERVING`, records the call time, and saves the change.
7. The server returns the result to the staff client.

**Acceptance criteria:**

- A valid staff PIN is required.
- No more than one ticket may have status `SERVING` at a time.
- If a ticket is already being served, the operation is rejected with `ALREADY_SERVING`.
- If no ticket is waiting and no ticket is active, the operation returns `QUEUE_EMPTY`.
- The waiting ticket is selected by the server, according to FIFO order.
- Selection and status change must be protected against conflicting concurrent requests.
- The staff client provides feedback on the result and can retrieve the updated queue.

### FR-05 — Complete the Current Service

**Actor:** Service Staff.

The system shall allow authorized staff to complete the ticket currently being served.

**Main flow:**

1. The staff member identifies and confirms the current active ticket.
2. The client sends the active ticket number and staff PIN to the server.
3. The server validates the PIN and locates the ticket.
4. The server verifies that the ticket has status `SERVING`.
5. The server changes the ticket status to `DONE`, records the completion time, and persists the change.
6. The server returns the result to the staff client.

**Acceptance criteria:**

- A valid staff PIN is required.
- Only a ticket with status `SERVING` may be completed.
- A ticket with status `WAITING` or `DONE` must not be completed.
- Rejected operations must not change the ticket status or timestamps.
- A successful completion is stored in SQLite.
- Completion does not automatically call the next ticket.
- The staff client provides the operation result and can retrieve the updated queue.

### FR-06 — Persist Queue Data

The system shall store queue records in a server-side SQLite database.

**Acceptance criteria:**

- Queue records are retained after a normal server shutdown and restart using the same database.
- Restarting the server must not cause existing ticket numbers to be reused or duplicated.
- Ticket status changes and their associated timestamps are recorded persistently.
- The existing active ticket, if any, remains identifiable after a normal server restart.
- The client does not access or modify the SQLite database directly.

### FR-07 — Handle Connection Failures and Errors

The system shall handle errors that may occur during input validation, communication, authorization, and server-side processing.

**Required scenarios:**

- The server is unavailable or stopped.
- A connection is refused, interrupted, or times out.
- A client disconnects before or during request processing.
- A request contains malformed JSON or has an invalid structure.
- A request contains an unsupported command.
- User input fails validation.
- A protected staff operation is requested with an invalid or missing PIN.
- A ticket cannot be found or its status does not allow the requested operation.
- The server encounters an internal or database error.
- The client cannot parse or use a received response.

**Acceptance criteria:**

- The client provides understandable feedback rather than silently treating failed communication as a successful operation.
- A server outage is detected when the client makes a request that fails. An idle client is not required to detect the outage immediately.
- A disconnected client or failed request does not terminate the server or prevent other clients from being served.
- The server handles incomplete requests without performing the requested operation.
- Communication uses a configured timeout; the initial default is five seconds.
- Socket operations are performed without blocking normal GUI event processing while a request is pending.
- Socket resources and request-handling threads are released when processing ends or communication fails.
- The system does not automatically retry an operation that changes queue data when its outcome is uncertain. Users are directed to verify the queue or ticket state before retrying.
- When the server becomes available again, the client can attempt a new request or Refresh without requiring a permanent connection.

> **Connection status:** Each TCP connection is used for one request and one response. A GUI connection indicator therefore reflects the most recent communication attempt, not a persistent authenticated session or continuous availability monitoring.

---

## 6. Business Rules

### 6.1 Ticket Status

| Status | Meaning |
| --- | --- |
| `WAITING` | The student is waiting for service. |
| `SERVING` | The student is currently being served. |
| `DONE` | The service has been completed. |

Allowed state transitions:

```text
WAITING --> SERVING --> DONE
```

All other state transitions are outside the scope of this version.

### 6.2 Ticket Numbering

1. Ticket numbers are generated by the server.
2. A ticket number consists of the letter `Q` followed by at least four decimal digits (e.g., `Q0001`, `Q9999`, and `Q10000`).
3. Each stored ticket number must be unique.
4. Ticket numbers are based on the identity of the stored record.
5. The first version does not automatically reset ticket numbers every day.

### 6.3 Queue Order

- Queue processing follows the **First In, First Out (FIFO)** principle.
- Earlier registered waiting tickets are called first.
- Queue order is determined by the recorded creation time, with the database record ID used to break ties when creation times are equal.
- The server, not the client, determines the service order.

### 6.4 Service Counter Rules

- The first version supports one service category and one service counter.
- At most one ticket may have status `SERVING`.
- The next ticket may be called only after the current ticket has been completed.
- Completing a ticket returns the counter to an idle state until staff explicitly call the next ticket.

### 6.5 Access Control and Privacy

- Students do not need an account or a PIN to obtain a ticket or use public queue functions.
- Staff operations require a PIN validated by the server for each protected request.
- A staff PIN is not a persistent login session or an individual staff account.
- Student names are excluded from public queue information and public ticket lookup responses, including the Queue Display.
- Student names may be returned for authorized staff operations only where needed.
- The staff PIN must not be embedded in the client source code, committed as a real credential, or exposed in response messages.
- Use fictional student names and a dedicated test PIN for demonstrations and testing.

### 6.6 Estimated Waiting Time

The initial average service duration is **5 minutes per ticket**. The server calculates the estimated waiting time from the current queue state.

For a waiting ticket:

```text
Estimated waiting time (minutes) =
    (queue position - 1 + active ticket count) × 5
```

The active ticket count is 1 if a ticket is currently being served, or 0 otherwise. Queue position is counted among waiting tickets only, starting at 1.

If a ticket is second in the waiting queue while another ticket is being served:

```text
(2 - 1 + 1) × 5 = 10 minutes
```

| Ticket status | Position | Estimated wait |
| --- | --- | --- |
| `WAITING` | 1 or greater | Non-negative estimated minutes |
| `SERVING` | 0 | 0 minutes |
| `DONE` | Not applicable | Not applicable |

This value is an approximate waiting time based on a fixed service duration. It does not account for the remaining duration of an active service and is not a guaranteed service time.

---

## 7. User Interface Requirements

The desktop client provides three navigable views: Student Dashboard, Staff Dashboard, and Queue Display. The interface uses Indonesian user-facing labels in the current application. This English document uses English names to describe their functions and includes the existing labels where useful.

### 7.1 Student Dashboard

The Student Dashboard shall provide:

- Application name and navigation.
- Student name input.
- **Ambil Nomor** (Take Ticket) button.
- Newly assigned ticket number and status feedback.
- Ticket number input and **Cek Status** (Check Status) button.
- Ticket status, queue position, and estimated waiting time.
- Current ticket and waiting ticket count.
- List of waiting ticket numbers.
- **Refresh** button for public queue information.
- Connection status or an understandable connection error message.

### 7.2 Staff Dashboard

The Staff Dashboard shall provide:

- Masked staff PIN input.
- Current ticket number and student name.
- Waiting queue table displaying ticket numbers and student names.
- Waiting ticket count.
- **Panggil Berikutnya** (Call Next) and completion actions.
- Confirmation of ticket completion.
- **Refresh** button.
- Connection status and operation feedback.

Staff authorization is checked by the server when a protected action is requested. Opening the Staff Dashboard does not by itself authorize access to private queue information.

### 7.3 Public Queue Display

The Queue Display shall provide:

- A prominent current ticket number.
- Total number of waiting tickets.
- A public list of waiting ticket numbers in FIFO order.
- **Refresh** button for manually retrieving the latest queue information.
- Feedback when the queue is empty, unavailable, or cannot be refreshed.

The Queue Display shall not provide student-name information, ticket creation controls, staff-only controls, or an additional authorization role.

### 7.4 Visual Design Guidelines

The interface should remain simple, consistent, readable, and easy to understand.

The following baseline palette reflects the design direction used in the application. Component-specific colors may be adjusted for readability and contrast.

| Role | Color | Usage |
| --- | --- | --- |
| Primary | `#14213D` | Application identity and header |
| Secondary | `#3B82F6` | Accent and interactive elements |
| Background | `#F8FAFC` | Main application background |
| Surface | `#FFFFFF` | Cards and content areas |
| Success | `#16A34A` | Successful operations and positive status |
| Warning | `#F59E0B` | Waiting state or information requiring attention |
| Danger | `#DC2626` | Errors and failed operations |
| Text | `#1E293B` | Primary text |

**UI principles:**

- Ticket numbers should be easy to locate and read.
- Text labels should communicate status rather than relying on color alone.
- Primary actions should be identifiable.
- Each user action should provide clear feedback.
- Views should not present a successful result when the request or response is invalid.
- Data obtained from previous requests should not be mistaken for a newly retrieved server state after a failed refresh.
- Network requests should run outside the GUI event-processing thread so the application remains responsive.

---

## 8. Non-functional Requirements

| ID | Aspect | Requirement / Target |
| --- | --- | --- |
| NFR-01 | Performance | The target response time for a normal request in a local-area network (LAN) is at most 1 second. |
| NFR-02 | Concurrent Access | The server is targeted to support at least 10 concurrent clients in a controlled test scenario without violating queue consistency. |
| NFR-03 | Reliability | A single failed or disconnected client must not stop the server or other clients from functioning. |
| NFR-04 | Persistence | Queue records and their statuses remain available after restarting the server normally with the same database. |
| NFR-05 | Usability | Users should understand navigation, core actions, and operation feedback without lengthy instructions. |
| NFR-06 | Access Control | Staff-only requests must be validated against the server-side PIN. |
| NFR-07 | Privacy | Public queue information and public ticket lookup results must not expose student names. |
| NFR-08 | Maintainability | Presentation, network communication, queue business logic, data models, and persistence are separated into components with clear responsibilities and documented interfaces. |

> **Evaluation conditions:** These are acceptance targets, not measured outcomes. The one-second target concerns normal request–response latency on a LAN, not a guarantee under every workload. The five-second socket timeout is distinct from the performance target. Record the hardware, software, network, workload, test results, and failures in the test evidence.

---

## 9. Product Architecture Overview

AntriKampus is a layered desktop client–server application. Its architecture separates presentation, network communication, business logic, the ticket model, and persistence.

### 9.1 Client

The client is responsible for:

- Displaying the Student Dashboard, Staff Dashboard, and public Queue Display using Tkinter.
- Collecting and validating user input where appropriate.
- Encoding requests as JSON and communicating with the server through TCP sockets.
- Receiving and interpreting responses.
- Presenting server results, operation feedback, and connection errors.
- Retrieving updated queue information on demand.

The client must not determine the next ticket to be served or update the database directly.

### 9.2 Server

The server is responsible for:

- Listening for incoming TCP client connections.
- Reading and validating JSON requests according to the communication protocol.
- Validating the staff PIN for protected operations.
- Delegating queue operations to the queue management component.
- Handling incoming connections with multiple threads.
- Coordinating operations that could otherwise conflict.
- Returning JSON responses and handling communication or processing failures.

The server is the authoritative source of ticket numbers, queue order, ticket status, and waiting-time estimates.

### 9.3 Database

SQLite is managed by the server and is responsible for:

- Storing queue ticket records.
- Retrieving ticket information.
- Persisting status changes and timestamps.
- Enforcing ticket-number uniqueness and valid status values.

**Architectural constraint:** Clients must not read or modify the SQLite database directly. All access to queue data is mediated by the server.

For detailed class relationships, module responsibilities, data design, and implementation interfaces, refer to `design.md`. For message formats and command semantics, refer to `protocol.md`.

---

## 10. Technologies

| Component | Technology | Purpose |
| --- | --- | --- |
| Programming language | Python 3 | Application implementation |
| GUI | Tkinter and ttk | Desktop user interface |
| Networking | TCP sockets | Client–server communication |
| Data exchange | JSON (UTF-8) | Request and response representation |
| Concurrency | Python threading | Concurrent connections and responsive GUI communication |
| Database | SQLite | Persistent queue data storage |
| Testing | Python `unittest` | Automated unit, protocol, and integration tests |
| Version control | Git and GitHub | Source code and documentation management |

---

## 11. Product Success Criteria

The MVP is considered successful when evidence demonstrates that:

1. Students can obtain a queue ticket through the GUI.
2. Ticket numbers are generated by the server, remain unique, and are stored correctly.
3. Students can check ticket status, queue position, and estimated waiting time.
4. Students and public display viewers can retrieve queue information without student names.
5. Authorized service staff can view complete queue information.
6. Staff can call the next waiting ticket and complete the current service.
7. Service order follows FIFO and no more than one ticket is being served.
8. Multiple clients retrieve their information from the same server.
9. Ticket records remain available after a normal server restart.
10. Server and client connection failures are handled without corrupting the queue.
11. The defined concurrent-access and performance targets are evaluated using appropriate test scenarios.
12. Core requirements have traceable test evidence, including the results of actual end-to-end testing.

A requirement that has not been tested or has failed testing must be recorded accordingly rather than reported as achieved.

---

## 12. High-Level Test Plan

Detailed test cases are maintained in `test_plan.md`.

| Test Area | Focus |
| --- | --- |
| Functional and Unit Testing | Ticket creation, status, position, wait estimates, FIFO, calling, and completion. |
| Protocol and Authorization Testing | Valid and invalid messages, framing, PIN validation, public response privacy, and error codes. |
| Stub and Interface Testing | Test client–server and other component contracts using controlled responses and failure scenarios. |
| Integration and GUI Testing | Verify the Student Dashboard, Staff Dashboard, and public Queue Display with the actual server. |
| Multi-client and Concurrency Testing | Verify unique ticket numbers, a single active ticket, and consistent queue state when requests overlap. |
| Persistence Testing | Reopen the same database and restart the server to verify retained state. |
| Network Failure Testing | Verify server-down and client-down handling, timeouts, uncertain mutation outcomes, and recovery. |
| Distributed Testing | Run the server and clients on separate devices over a trusted LAN. |
| Performance Testing | Measure response times and evaluate the defined performance and concurrency targets. |
| Usability Testing | Observe whether users can perform basic tasks and understand the interface and feedback. |

Actual results, PASS/FAIL/BLOCKED/NOT RUN status, and supporting evidence must be recorded after testing. Stub tests and loopback tests do not by themselves establish successful integration with the real server or operation across separate networked devices.

---

## 13. Risks and Mitigation

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Server unavailable | Clients cannot retrieve or modify queue data. | Handle failed requests and allow manual recovery through a new request. |
| Lost response or interrupted connection | The outcome of a mutation may be unknown. | Use timeouts, avoid automatic mutation retries, and verify server state before retrying. |
| Concurrent requests | Ticket duplication or conflicting status changes may occur. | Protect critical queue operations with synchronization and use database transactions. |
| Invalid JSON or request fields | Requests cannot be processed reliably. | Validate message structure and input on the server. |
| Incorrect staff PIN | Unauthorized use of staff functions may be attempted. | Validate the PIN server-side for each protected operation. |
| Public exposure of student names | Personal information may be disclosed. | Return only public fields to student and display views; use fictional data in testing. |
| Outdated queue information | A manually refreshed view may no longer match the server state. | Provide manual refresh and explicit communication-failure feedback; treat the previous response as a snapshot. |
| Database failure | A queue operation may not be persisted successfully. | Use database transactions, report errors, and avoid claiming success before storage completes. |
| Limited development time | Core requirements may remain unverified. | Prioritize the MVP and avoid unrelated features. |
| Interface mismatch | Frontend and backend components may interpret requests differently. | Maintain one protocol specification, synchronize component interfaces, and run contract and integration tests. |

---

## 14. Product Limitations

1. The first version supports one service category and one service counter.
2. Queue information is updated through manual requests and Refresh actions; no periodic refresh or automatic push mechanism is included.
3. Estimated waiting time uses a fixed initial average service duration.
4. Students do not use individual accounts. A ticket may be looked up by its number without a login.
5. The staff PIN is a simple shared authorization mechanism rather than individual account management.
6. Communication uses TCP without TLS; transmitted information and PINs are not encrypted by this application.
7. A lost response after a modifying request has been sent may leave the result uncertain.
8. The database is local to the server; production deployment, high availability, and advanced operational controls are outside the MVP.
9. The application is intended for academic demonstration on a trusted local network, rather than production operation on a public network.

---

## 15. Relationship to Final Project Assessment

The following mapping reflects the grading components listed in the EF234302 OOP Final Exam specification.

| Assessment Component | Points | Contribution of the PRD |
| --- | ---: | --- |
| Design | 20 | Defines the product problem, users, scope, requirements, constraints, and success criteria. |
| Implementation | 50 | Provides the baseline for features, technology choices, and expected system behavior. |
| Analysis / Evaluation | 25 | Defines measurable criteria and requirements that should be evaluated using actual test evidence. |
| Conclusion | 5 | Provides a baseline for comparing the original product objectives with the final outcome. |
| **Total** | **100** | |

The PRD supports the project's documentation requirements but does not replace the system design, detailed interface specification, source code, user documentation, test evidence, or the final project report.

---

## 16. Assumptions and Baseline Decisions

The project is based on the following decisions:

- One server is the central authority for all queue operations.
- SQLite is accessed only by the server.
- One service counter can have at most one ticket in the `SERVING` state.
- The server generates unique ticket numbers and stores them persistently.
- Queue service order follows FIFO.
- Students can obtain and check tickets without an account.
- A server-validated PIN protects staff operations.
- Public information does not include student names.
- The public Queue Display reuses the student/public queue information contract and introduces no additional command or role.
- Client and server exchange messages using the JSON-based TCP protocol specified in `protocol.md`.
- Queue information is retrieved on demand, and connection status is based on communication attempts rather than a permanent session.

Any proposed change to these baseline decisions should be reviewed by the team. Once agreed, the PRD, system design, communication protocol, source code, and affected test cases should be updated consistently.

---

**End of Document — AntriKampus PRD v1.1**
