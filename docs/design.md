# AntriKampus — System Design Document
# AntriKampus — System Design Document

| Information | Details |
| --- | --- |
| Product name | AntriKampus |
| Document type | System Design Document (SDD) |
| Version | 1.1 |
| Status | Revised design baseline — pending team review and system validation |
| Original date | 15 December 2026 |
| Revision date | 18 December 2026 |

---

## 1. Introduction

### 1.1 Background

AntriKampus is a desktop-based digital queue management application for campus administrative services. Students obtain tickets and monitor their queue status, service staff manage ticket progression, and a dedicated public Queue Display presents queue information without student names.

The system uses a client–server design in which the server is the authoritative source of queue data, ticket numbering, status transitions, and waiting-time calculations. Desktop clients send JSON messages over TCP sockets. The server applies the queue rules and interacts with a local SQLite database.

### 1.2 Design Objectives

The design aims to:

1. Separate presentation, network communication, business logic, domain data, and database access.
2. Apply object-oriented programming through clearly defined classes, interfaces, responsibilities, inheritance, and object relationships.
3. Support three GUI views without introducing unnecessary server commands or authorization roles.
4. Maintain a single authoritative queue shared by multiple clients.
5. Preserve data integrity through synchronization, database transactions, and validation.
6. Define interfaces that can be implemented and tested independently.
7. Keep the MVP simple enough for an academic demonstration and consistent with PRD v1.1.

### 1.3 Design Scope

The design follows the MVP defined in the PRD:

- One service category, one service counter, and one server process.
- Student Dashboard, Staff Dashboard, and Public Queue Display.
- Two protocol access roles: `STUDENT` (public) and `STAFF` (PIN-protected). The display is a public view, not a third protocol role.
- Three ticket states: `WAITING`, `SERVING`, and `DONE`.
- TCP communication with UTF-8 JSON and newline message framing.
- One connection per request–response exchange.
- SQLite persistence on the server.
- Manual queue refresh; staff views request an additional refresh following successful call and completion actions.
- No individual student accounts, automatic queue reset, automatic promotion of the next ticket, periodic polling of server data, public internet deployment, or TLS.

---

## 2. System Design Principles

| Principle | Application in AntriKampus |
| --- | --- |
| Separation of Concerns | GUI, network communication, business rules, ticket model, and persistence are implemented in different modules. |
| Single Source of Truth | The server owns ticket creation, queue order, state, and estimated waiting time. |
| Encapsulation | Classes group state and related behavior; server and repository helper methods use a leading underscore convention for internal operations. Python attributes are generally public in the present implementation. |
| Abstraction | `QueueRepository` defines the persistence interface used by `QueueManager`, separating business logic from SQL. |
| Inheritance | `SQLiteQueueRepository` inherits the abstract repository contract; `QueueGUI` and the three views inherit Tkinter widget classes. |
| Polymorphism | A compatible repository implementation can be supplied to `QueueManager`; view classes share the Tkinter frame interface and can be registered with the application shell. |
| Simplicity | The application uses one counter, one ticket entity, and six commands rather than additional unneeded services. |
| Interface Consistency | Request and response fields follow the communication contract in `protocol.md`. |
| Integrity and Reliability | Business-rule checks, an application-level lock, database transactions, and constraints protect queue consistency in the intended single-server architecture. |

### 2.1 Overall System Flow

```mermaid
flowchart TB
    subgraph CLIENT["Desktop client process (one of multiple possible instances)"]
        GUI["QueueGUI — Tkinter application shell"]
        STUDENT["StudentView"]
        STAFF["StaffView"]
        DISPLAY["DisplayView"]
        C["QueueClient"]
        GUI --> STUDENT
        GUI --> STAFF
        GUI --> DISPLAY
        STUDENT --> C
        STAFF --> C
        DISPLAY --> C
    end

    C <-->|"TCP / newline-delimited UTF-8 JSON"| S

    subgraph SERVER["Single server process"]
        S["QueueServer"]
        M["QueueManager"]
        R["QueueRepository — abstract contract"]
        SQ["SQLiteQueueRepository"]
        T["Ticket model"]
        S --> M
        M --> R
        R -.->|"implemented by"| SQ
        M -.-> T
        SQ -.-> T
        SQ --> DB[("SQLite: antrikampus.db")]
    end
```

---

## 3. Architecture Design

### 3.1 Application Layers

#### A. Presentation Layer

**Modules:** `gui/app.py`, `gui/student_view.py`, `gui/staff_view.py`, `gui/display_view.py`, and `gui/styles.py`.

- `QueueGUI` owns the main Tkinter window, registered page classes, navigation, and shared connection indicator.
- `StudentView` collects student input, requests ticket creation and lookup, displays ticket results, and refreshes public queue information.
- `StaffView` collects a masked PIN, retrieves authorized queue information, tracks the currently displayed active ticket, and requests calling or completing a ticket.
- `DisplayView` presents the current ticket, waiting count, and public waiting list using the same public server command as the Student Dashboard.
- `Theme` and `setup_styles(root)` set shared UI styling and widget appearance.


#### B. Communication Layer

**Modules:** `network/client.py`, `network/server.py`, `network/protocol.py`.

`QueueClient` validates and encodes client requests, opens a TCP connection, sends the request, reads one framed response, validates the response envelope, and closes the connection. Its transport implementation is independent of Tkinter.

`QueueServer` listens for incoming connections, creates a handler thread for each accepted connection, reads and decodes a framed request, validates the command and required fields, checks the staff PIN when appropriate, delegates business operations, and serializes the response.

`protocol.py` provides the backend's shared constants, `QueueError`, newline-delimited message encoding, JSON decoding, and error-response construction. In the supplied implementation, `QueueClient` has its own encoding, decoding, and size-limit logic; interoperability depends on consistent message contracts rather than a shared codec implementation.

#### C. Business Logic and Domain Model Layer

**Modules:** `logic/queue_manager.py`, `model/ticket.py`.

`QueueManager` implements ticket creation, lookup, queue snapshots, FIFO selection, queue position and waiting-time calculations, single-active-ticket rules, and service completion. It depends on an injected repository and owns the lock protecting critical operations.

`Ticket` represents a record with a ticket number, student name, status, internal ID, and timestamps. It does not access the network or database by itself.

#### D. Data Access Layer

**Modules:** `data/repository.py`, `data/sqlite_repository.py`.

`QueueRepository` is an abstract base class defining the database operations required by the business logic. It is the generic interface between the queue manager and data storage.

`SQLiteQueueRepository` implements the abstract methods using SQL, converts rows into `Ticket` objects, initializes the database schema, and controls connection and transaction lifetimes.

### 3.2 Project Directory Structure

The following structure reflects the project directory supplied by the team. Generated cache directories and local runtime database files are omitted from the source tree.

```text
antrikampus/
├── .gitignore
├── run_server.py
├── run_client.py
├── data/
│   ├── __init__.py
│   ├── repository.py
│   └── sqlite_repository.py
├── docs/
│   ├── PRD.md
│   ├── design.md
│   ├── protocol.md
│   └── test_plan.md
├── gui/
│   ├── app.py
│   ├── student_view.py
│   ├── staff_view.py
│   ├── display_view.py
│   └── styles.py
├── logic/
│   ├── __init__.py
│   └── queue_manager.py
├── model/
│   ├── __init__.py
│   └── ticket.py
├── network/
│   ├── __init__.py
│   ├── client.py
│   ├── protocol.py
│   └── server.py
└── tests/
    ├── __init__.py
    ├── helpers.py
    ├── server_case.py
    ├── stub_server.py
    ├── test_client.py
    ├── test_concurrency.py
    ├── test_manager.py
    ├── test_protocol.py
    └── test_repository.py
```

At runtime, `run_server.py` uses the relative path `antrikampus.db` for SQLite. When launched from the project root, this places the database in that root directory. The existing database is reused if it is present. It is not a required Python source file, and the client does not open it.

### 3.3 Startup and Runtime Configuration

| Component | Configuration | Current design |
| --- | --- | --- |
| Server entry point | `run_server.py` | Creates a repository, queue manager, and server, then starts the listener. |
| Server bind address | `0.0.0.0` | Default to accept connections on available IPv4 interfaces. |
| Server port | `5050` | Default from the backend protocol constants. |
| Staff authorization | `ANTRIKAMPUS_STAFF_PIN` | Read from the server environment; the server entry point exits if the value is missing or empty. |
| Database | `antrikampus.db` | Relative path supplied to `SQLiteQueueRepository`. |
| Server socket timeout | 5 seconds | Per accepted client socket, configurable through the QueueServer constructor. |
| Client entry point | `run_client.py` | Parses arguments, creates QueueClient and QueueGUI, and starts the Tkinter event loop. |
| Client host | `--host`, default `127.0.0.1` | Use the server's private LAN IP when on another device. |
| Client port | `--port`, default `5050` | Must be within 1–65535. |
| Client timeout | `--timeout`, default 5 seconds | Must be positive; used for socket connection and communication. |
| Preview mode | `--preview` | Creates the GUI with no socket client. This mode is for visual inspection and is not an end-to-end demonstration. |


### 3.4 Component and Interface Boundaries

| Consumer | Provider | Interface | Expected Contract |
| --- | --- | --- | --- |
| StudentView, StaffView, DisplayView | QueueClient | `send_request(request)` | Accepts a Python dictionary and returns a response dictionary, or raises a client/protocol exception. |
| QueueClient | QueueServer | TCP / JSON | One request object and one response object, UTF-8, terminated by newline; commands and response fields are defined in the protocol. |
| QueueServer | QueueManager | Public manager methods | Validated business-operation inputs; returns Ticket objects, queue snapshots, or position information; raises QueueError for recognized business failures. |
| QueueManager | QueueRepository | Abstract persistence methods | Receives Ticket objects or lookup values; returns records in the specified order; persists successful changes. |
| SQLiteQueueRepository | SQLite | SQL / transaction | Schema constraints, parameterized values, and managed connections. |
| QueueGUI | Registered view classes | Constructor `(parent, app)` and ttk.Frame interface | Creates and displays the selected page; view accesses shared application state and client through `app`. |


---

## 4. Actors and Use Case Design

### 4.1 Actors

| Actor | Description | Access |
| --- | --- | --- |
| Student | Requests campus administrative service. | Obtain a ticket, view public queue information, and check a ticket. |
| Service Staff | Manages service at the counter. | View staff queue information, call the next ticket, and complete service using a valid PIN. |
| Public Queue Display Viewer | Monitors the queue through the dedicated display. | Read-only public queue information. No additional server role or PIN is required. |

### 4.2 Use Case Diagram

The following Mermaid flowchart uses a use-case-style representation to show actor interactions with the system.

```mermaid
flowchart LR
    ST["Student"]
    SF["Service Staff"]
    PV["Public Queue Display Viewer"]

    subgraph AK["AntriKampus"]
        direction TB
        U1(("UC-01 Obtain Queue Ticket"))
        U2(("UC-02 View Public Queue"))
        U3(("UC-03 Check Ticket"))
        U4(("UC-04 View Staff Queue"))
        U5(("UC-05 Call Next Ticket"))
        U6(("UC-06 Complete Service"))
        U7(("UC-07 Validate Staff PIN"))
    end

    ST --- U1
    ST --- U2
    ST --- U3
    PV --- U2
    SF --- U4
    SF --- U5
    SF --- U6
    U4 -.->|"includes"| U7
    U5 -.->|"includes"| U7
    U6 -.->|"includes"| U7
```

### 4.3 Use Case Descriptions

| ID | Use case | Actor | Preconditions | Successful result |
| --- | --- | --- | --- | --- |
| UC-01 | Obtain Queue Ticket | Student | A valid name and an available server. | A new unique ticket is stored as WAITING and its number is displayed. |
| UC-02 | View Public Queue | Student / Public Queue Display Viewer | Server is available. | Current ticket, waiting count, and FIFO waiting list are returned without student names. |
| UC-03 | Check Ticket | Student | A valid existing ticket number. | Ticket status, position, and estimated wait are returned. |
| UC-04 | View Staff Queue | Service Staff | Server is available and PIN is valid. | Current and waiting ticket data, including student names, are returned. |
| UC-05 | Call Next Ticket | Service Staff | Valid PIN, no SERVING ticket, at least one WAITING ticket. | The earliest WAITING ticket changes to SERVING and call time is recorded. |
| UC-06 | Complete Service | Service Staff | Valid PIN and a ticket in SERVING state. | That ticket changes to DONE and completion time is recorded. |
| UC-07 | Validate Staff PIN | Service Staff (included interaction) | A protected request is submitted. | Server authorizes the request if the PIN matches its configured value; otherwise it rejects it. |

### 4.4 Access Rules

- Public queue retrieval uses `GET_QUEUE` with `role: "STUDENT"`.
- `GET_TICKET` and `TAKE_TICKET` are also public operations.
- `GET_QUEUE` with `role: "STAFF"`, `CALL_NEXT`, and `COMPLETE_TICKET` are protected requests.
- Protected requests are authorized individually; opening the Staff Dashboard does not create an authenticated session.
- The server uses public and staff response projections to control exposure of student names.
- Invalid, missing, or non-string PIN values are rejected with `NOT_AUTHORIZED`.
- The client must not grant staff privileges merely because the user selects the Staff Dashboard.

---

## 5. Class Design

### 5.1 Class Inventory

| Class | Module | Responsibility |
| --- | --- | --- |
| QueueGUI | gui/app.py | Main window, view registration, navigation, connection status, and shared client reference. |
| StudentView | gui/student_view.py | Student ticket creation, ticket lookup, public queue retrieval, and presentation. |
| StaffView | gui/staff_view.py | PIN input, staff queue retrieval, active-ticket actions, and feedback. |
| DisplayView | gui/display_view.py | Read-only public queue summary and waiting list. |
| Theme | gui/styles.py | Shared color and font constants for GUI styling. |
| QueueClient | network/client.py | Encode requests, connect, receive framed responses, and report client errors. |
| QueueServer | network/server.py | Listen, read and validate requests, check PIN, delegate business operations, and send responses. |
| QueueManager | logic/queue_manager.py | Ticket state, business rules, FIFO, position, waiting estimates, and locking. |
| Ticket | model/ticket.py | One ticket record. |
| QueueRepository | data/repository.py | Abstract persistence contract. |
| SQLiteQueueRepository | data/sqlite_repository.py | Concrete SQLite implementation of the repository. |
| QueueError | network/protocol.py | Structured server-side request or business error with a code and message. |
| QueueClientError | network/client.py | Base exception for client communication/protocol errors. |
| ClientConnectionError | network/client.py | Connection establishment, socket, or timeout failure. |
| ClientProtocolError | network/client.py | Invalid request encoding or invalid/incomplete response. |

### 5.2 Class Diagrams

The full design is split into a frontend and backend class diagram to make relationships and method signatures readable. Only important attributes and methods are shown. Public attributes in the actual Python code use the plus notation; leading-underscore helpers use a minus notation for readability, not enforced Python access restrictions.

#### A. Frontend and Client

```mermaid
classDiagram
    direction TB
    class Tk
    class Frame

    class QueueGUI {
        +client
        +mode : str
        +current_page
        +views : dict
        +nav_buttons : dict
        +last_ticket_number : str
        +connection_text
        +register_view(page, view_class)
        +show_page(page)
        +show_student_dashboard()
        +show_staff_dashboard()
        +show_display()
        +set_connection_status(connected)
    }

    class StudentView {
        +app
        +name_var
        +ticket_var
        +status_var
        +take_ticket()
        +check_ticket()
        +refresh_queue()
        +show_new_ticket(response)
        +show_ticket_status(response)
        +show_queue(response)
        +send_request(request, on_success)
        +set_busy(busy)
    }

    class StaffView {
        +app
        +pin_var
        +active_ticket
        +busy : bool
        +get_pin()
        +refresh_queue()
        +call_next()
        +complete_ticket()
        +show_queue(response)
        +show_called_ticket(response)
        +show_completed_ticket(response)
        +clear_queue()
        +send_request(request, on_success)
        +destroy()
    }

    class DisplayView {
        +app
        +busy : bool
        +results
        +poll_job
        +refresh_queue()
        +show_queue(response)
        +send_request(request)
        +check_result()
        +set_busy(busy)
        +destroy()
    }

    class QueueClient {
        +host : str
        +port : int
        +timeout : float
        +MAX_REQUEST_BYTES : int
        +MAX_RESPONSE_BYTES : int
        +encode_request(request)
        +receive_response(connection)
        +send_request(request)
    }

    class Theme {
        +PRIMARY
        +SECONDARY
        +BACKGROUND
        +SURFACE
        +FONT_TITLE
        +FONT_TICKET
    }

    Tk <|-- QueueGUI
    Frame <|-- StudentView
    Frame <|-- StaffView
    Frame <|-- DisplayView
    QueueGUI --> QueueClient : client
    QueueGUI ..> StudentView : registers and creates
    QueueGUI ..> StaffView : registers and creates
    QueueGUI ..> DisplayView : registers and creates
    StudentView --> QueueGUI : app
    StaffView --> QueueGUI : app
    DisplayView --> QueueGUI : app
    StudentView ..> QueueClient : uses app.client
    StaffView ..> QueueClient : uses app.client
    DisplayView ..> QueueClient : uses app.client
    QueueGUI ..> Theme : styles
    StudentView ..> Theme : styles
    StaffView ..> Theme : styles
    DisplayView ..> Theme : styles
```

`Tk` denotes `tkinter.Tk` and `Frame` denotes `tkinter.ttk.Frame`. The application owns the currently displayed page widget and destroys the old content when the user navigates to another page. The registry stores view classes, not permanently mounted instances of all three dashboards.

#### B. Backend and Persistence

```mermaid
classDiagram
    direction TB

    class QueueServer {
        +manager
        +staff_pin : str
        +host : str
        +port : int
        +client_timeout : float
        +running : bool
        +start_server(ready)
        +accept_connection()
        +handle_client(conn, address)
        +process(request)
        +is_valid_staff_pin(pin)
        +stop_server()
        -_read_line(conn)
        -_check_pin(request)
    }

    class QueueManager {
        +repository
        +lock
        +average_service_minutes : int
        +create_ticket(name)
        +get_queue()
        +get_ticket(ticket_number)
        +get_position(ticket_number)
        +call_next()
        +complete_ticket(ticket_number)
    }

    class QueueRepository {
        <<abstract>>
        +save_ticket(ticket)
        +find_ticket(ticket_number)
        +get_all_tickets()
        +get_next_waiting()
        +get_serving()
        +update_status(ticket_number, status, timestamp)
    }

    class SQLiteQueueRepository {
        +db_path
        +initialize()
        +save_ticket(ticket)
        +find_ticket(ticket_number)
        +get_all_tickets()
        +get_next_waiting()
        +get_serving()
        +update_status(ticket_number, status, timestamp)
        -_connect()
        -_select(clause, params)
    }

    class Ticket {
        +id
        +ticket_number
        +customer_name : str
        +status : str
        +created_at : str
        +called_at
        +completed_at
        +get_status()
        +to_dict()
    }

    class QueueClient {
        +send_request(request)
    }

    class QueueError {
        +code
        +message
    }

    QueueClient ..> QueueServer : TCP JSON contract
    QueueServer --> QueueManager : delegates
    QueueManager --> QueueRepository : depends on
    QueueRepository <|-- SQLiteQueueRepository
    QueueManager ..> Ticket : creates and reads
    SQLiteQueueRepository ..> Ticket : materializes
    QueueManager ..> QueueError : raises
    QueueServer ..> QueueError : raises and handles
```

The client/server arrow represents a network dependency, not a direct Python object reference or in-process method call.

#### C. Exception Hierarchy

```mermaid
classDiagram
    class Exception
    class QueueError {
        +code
        +message
    }
    class QueueClientError
    class ClientConnectionError
    class ClientProtocolError
    Exception <|-- QueueError
    Exception <|-- QueueClientError
    QueueClientError <|-- ClientConnectionError
    QueueClientError <|-- ClientProtocolError
```

A server-side QueueError is serialized as a structured JSON error response. It is not transmitted as a Python exception object. A received response with `ok: false` is a response dictionary; connection and protocol failures may instead raise client exceptions.

### 5.3 Component Class Interfaces

#### A. Ticket

Constructor:

```python
Ticket(customer_name, created_at, status="WAITING", id=None,
       ticket_number=None, called_at=None, completed_at=None)
```

| Attribute | Actual representation | Meaning |
| --- | --- | --- |
| id | int or None | Database ID, assigned on successful insertion. |
| ticket_number | str or None | Server-generated public number, assigned after insertion. |
| customer_name | str | Student name. |
| status | str | WAITING, SERVING, or DONE. |
| created_at | str | Server-generated ISO 8601 timestamp. |
| called_at | str or None | ISO 8601 timestamp of service start. |
| completed_at | str or None | ISO 8601 timestamp of service completion. |

`get_status()` returns the status. `to_dict()` returns a shallow copy of the object's attribute dictionary. Public network responses are not created by indiscriminately exposing this full dictionary; the server applies field projections to remove private or internal fields.

#### B. QueueRepository (Abstract Interface)

| Method | Contract |
| --- | --- |
| `save_ticket(ticket)` | Persists a new Ticket, assigns its database ID and unique ticket number, and returns the Ticket. |
| `find_ticket(ticket_number)` | Returns the matching Ticket or None. |
| `get_all_tickets()` | Returns all stored Ticket objects in FIFO order. |
| `get_next_waiting()` | Returns the first WAITING Ticket in FIFO order or None. |
| `get_serving()` | Returns the SERVING Ticket or None in the intended single-active-ticket model. |
| `update_status(ticket_number, status, timestamp)` | Updates a ticket's status and associated call/completion timestamp; returns its newly read record. |

The interface derives from Python's `ABC` and uses `@abstractmethod`. An implementation that provides these operations can be injected into the queue manager for testing or alternative persistence.

#### C. SQLiteQueueRepository

Constructor: `SQLiteQueueRepository(db_path)`.

- `initialize()` creates the table if it does not exist.
- `_connect()` is a context-managed connection factory with commit/rollback and cleanup.
- `_select(clause, params=())` retrieves rows and converts them to Ticket objects.
- The repository implements all six abstract operations listed above.
- FIFO queries order by `created_at, id`.
- `update_status()` selects the corresponding timestamp column for a SERVING or DONE transition. The caller (QueueManager) is responsible for validating allowed business transitions.

This class does not authorize users or decide which business operations are permitted.

#### D. QueueManager

Constructor: `QueueManager(repository, average_service_minutes=5)`.

| Method | Result and behavior |
| --- | --- |
| `create_ticket(name)` | Trims and validates name length, creates a Ticket in WAITING state, and delegates persistence. |
| `get_queue()` | Returns a pair: (current serving Ticket or None, list of waiting Tickets). No role argument is accepted. |
| `get_ticket(ticket_number)` | Validates ticket-number format, retrieves the record, or raises a recognized QueueError. |
| `get_position(ticket_number)` | Returns (Ticket, position, estimated wait). Position/estimate may be None for a DONE ticket. |
| `call_next()` | Rejects calls if a ticket is already active or no ticket is waiting; otherwise selects and updates the earliest WAITING record. |
| `complete_ticket(ticket_number)` | Checks the given record and changes a valid SERVING ticket to DONE. |

The surrounding server handles access roles and response serialization. The manager does not return role-specific JSON.

#### E. QueueServer

Constructor: `QueueServer(manager, staff_pin, host="0.0.0.0", port=DEFAULT_PORT, client_timeout=5.0)`.

| Method | Responsibility |
| --- | --- |
| `start_server(ready=None)` | Binds and listens on a TCP socket; sets the actual port; runs the acceptance loop. The optional event supports test setup. |
| `accept_connection()` | Accepts a connection and starts a daemon handler thread. |
| `handle_client(conn, address)` | Processes one request/response, handles errors, logs disconnection, and closes the accepted socket. |
| `process(request)` | Validates and dispatches one decoded command, delegates business work, and formats response fields. |
| `is_valid_staff_pin(pin)` | Checks type and compares the supplied PIN with the configured PIN using constant-time comparison. |
| `_check_pin(request)` | Raises NOT_AUTHORIZED if the PIN is missing or invalid. |
| `_read_line(conn)` | Accumulates bytes for a request until the newline delimiter, disconnect, or request-size limit. |
| `stop_server()` | Changes the running flag so the listening loop ends. |

Module-level helpers `require_text(request, field)`, `public_view(ticket)`, and `staff_view(ticket)` validate string fields and construct the appropriate response projections.

#### F. QueueClient

Constructor: `QueueClient(host="127.0.0.1", port=5050, timeout=5.0)`.

| Method | Responsibility |
| --- | --- |
| `encode_request(request)` | Accepts a dictionary with a string cmd, serializes UTF-8 JSON, checks the request byte limit, and appends a newline. |
| `receive_response(connection)` | Reads response chunks until newline, enforces a 1 MiB response limit, decodes UTF-8 JSON, and requires a dictionary containing a boolean ok field. |
| `send_request(request)` | Encodes request, opens a connection in a context manager, sends request, receives response, and returns the dictionary. |

The socket is closed by its context manager, so no separate `close_connection()` method exists. Timeouts and socket errors are mapped to ClientConnectionError. Invalid request encoding, incomplete responses, invalid JSON, and invalid response envelopes may produce ClientProtocolError. Command-specific success fields are interpreted by the corresponding view.

#### G. QueueGUI

Constructor: `QueueGUI(client=None)`, subclass of `tk.Tk`.

- Creates the header, navigation sidebar, content frame, and connection-status footer.
- Registers the three view classes and initially displays the Student Dashboard.
- `show_page(page)` replaces the current content with a new view instance.
- `show_student_dashboard()`, `show_staff_dashboard()`, and `show_display()` select their page keys.
- Stores the current page, a string mode (`"staff"` for staff, otherwise `"student"`), a shared client reference, and `last_ticket_number`.
- `set_connection_status(connected)` updates the footer according to the latest communication result.
- The last ticket number is shared in memory while the application remains open; it is not persisted by the client.

#### H. StudentView

Constructor: `StudentView(parent, app)`, subclass of `ttk.Frame`.

- `take_ticket()` validates the name and sends TAKE_TICKET.
- `show_new_ticket(response)` stores the returned ticket number in the application and updates the relevant widgets.
- `check_ticket()` trims and normalizes input to uppercase, checks ticket number format, and sends GET_TICKET.
- `show_ticket_status(response)` displays status, position, and estimated wait; None is presented as a dash.
- `refresh_queue()` sends public GET_QUEUE; `show_queue(response)` displays a queue snapshot.
- `send_request(request, on_success)` runs communication in a worker thread and polls a thread-safe result queue on the main Tkinter thread.
- `set_busy(busy)` disables action and navigation buttons during the operation.

#### I. StaffView

Constructor: `StaffView(parent, app)`, subclass of `ttk.Frame`.

- `get_pin()` rejects empty PIN input; authorization remains server-side.
- `refresh_queue()` sends protected GET_QUEUE; `show_queue(response)` updates the active ticket, waiting count, and table contents.
- `call_next()` sends CALL_NEXT; `show_called_ticket(response)` clears the prior queue display, shows success feedback, and requests a refresh.
- `complete_ticket()` requires a displayed active ticket and user confirmation before sending COMPLETE_TICKET.
- `show_completed_ticket(response)` clears the previous display, shows completion feedback, and requests a refresh.
- `clear_queue(*args)` clears the active ticket and private data; an input trace invokes it when the PIN changes.
- `send_request(request, on_success)` performs communication in a worker and handles the result on the Tkinter thread.
- `set_busy(busy)` disables controls including navigation and PIN entry during processing.
- `destroy()` removes the PIN trace before destroying the frame.

The StaffView's `active_ticket` is a local snapshot, not an authoritative lock. The server must revalidate the operation against its current state. See Section 16.2 for a layout issue identified in the supplied implementation.

#### J. DisplayView

Constructor: `DisplayView(parent, app)`, subclass of `ttk.Frame`.

- `refresh_queue()` constructs GET_QUEUE with role STUDENT.
- `show_queue(response)` displays current ticket number, waiting count, and waiting ticket numbers; it also checks the count and list consistency and the types of displayed numbers.
- `send_request(request)` starts a communication worker, places the result in an instance queue, and schedules `check_result()`.
- `check_result()` polls the queue and updates the GUI on the main event thread.
- `set_busy(busy)` disables Refresh and navigation while the request is pending.
- `destroy()` cancels a scheduled result-poll callback, if one exists, before destroying the frame.

The intended failure path is to clear or mark unavailable queue data and show a clear message. In the supplied source, error branches call `clear_display(...)`, which is not defined in DisplayView. This is an implementation gap, not an implemented interface method; see Section 16.2.

#### K. Theme and Protocol Helpers

`Theme` is a class of shared GUI constants. The module function `setup_styles(root)` configures ttk styles using those constants.

`protocol.py` defines `DEFAULT_PORT = 5050`, `MAX_REQUEST_BYTES = 4096`, `encode(message)`, `decode(raw)`, `error_response(code, message)`, and QueueError. It supports the server's framing and structured error contract.

### 5.4 Relationships and OOP Rationale

1. **Inheritance:** `QueueGUI` inherits Tk, the view classes inherit ttk.Frame, SQLiteQueueRepository inherits QueueRepository, and the client exception variants inherit QueueClientError.
2. **Abstraction:** QueueRepository specifies the required persistence operations independently of SQLite.
3. **Dependency injection and polymorphism:** QueueManager receives a repository through its constructor. QueueServer receives a manager, and QueueGUI receives a client. Their consumers can be exercised with compatible substitutes without rewriting their primary business logic.
4. **Association:** A manager holds its repository, a server holds its manager, and a view holds its application reference.
5. **Widget ownership:** QueueGUI manages its displayed frame through the Tkinter widget lifecycle; the registered view classes are instantiated as they are selected.
6. **Dependency over a protocol:** QueueClient and QueueServer interact through TCP/JSON, not through direct references.
7. **Encapsulation and responsibility:** Ticket groups record data, QueueManager enforces business rules, the repository owns SQL, and the server controls network-facing access and serialization.

The implementation demonstrates these OOP concepts without requiring artificial inheritance hierarchies or an additional design pattern for each class.

---

## 6. Data Design

### 6.1 Primary Entity

The MVP contains one persistent entity, `Ticket`. Student names are stored as ticket data, not as separate registered user accounts. The staff PIN is a server configuration value, not a database account record.

### 6.2 Table Structure

| Column | SQLite type | Constraint | Description |
| --- | --- | --- | --- |
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Internal record identity. |
| ticket_number | TEXT | NOT NULL, UNIQUE | Public ticket number. |
| customer_name | TEXT | NOT NULL | Name entered when obtaining the ticket. |
| status | TEXT | NOT NULL, CHECK | WAITING, SERVING, or DONE. |
| created_at | TEXT | NOT NULL | ISO 8601 creation timestamp. |
| called_at | TEXT | Nullable | ISO 8601 call timestamp. |
| completed_at | TEXT | Nullable | ISO 8601 completion timestamp. |

### 6.3 Actual SQL Schema

```sql
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_number TEXT NOT NULL UNIQUE,
    customer_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('WAITING', 'SERVING', 'DONE')),
    created_at TEXT NOT NULL,
    called_at TEXT,
    completed_at TEXT
);
```

The database enforces unique ticket numbers and valid status values. It does not independently enforce the complete state-transition graph or the single-SERVING rule; those rules are enforced by QueueManager under a shared application-level lock in the intended one-server architecture.

### 6.4 Ticket Number Generation and Example Records

The implementation inserts a new record with a temporary ticket number `PENDING`, retrieves the generated SQLite row ID, and updates the number to `Q` followed by a minimum of four zero-padded decimal digits. The insert and update are performed within the same database transaction. The returned Ticket object's ID and ticket number are filled after the transaction.

Example records (illustrative, not actual test output):

| id | ticket_number | customer_name | status | created_at | called_at | completed_at |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Q0001 | Andi | DONE | 2026-12-18T09:00:00+07:00 | 2026-12-18T09:02:00+07:00 | 2026-12-18T09:07:00+07:00 |
| 2 | Q0002 | Budi | SERVING | 2026-12-18T09:01:00+07:00 | 2026-12-18T09:08:00+07:00 | NULL |
| 3 | Q0003 | Citra | WAITING | 2026-12-18T09:03:00+07:00 | NULL | NULL |

The application does not delete completed records or reset ticket numbers during normal queue operations.

### 6.5 Time and FIFO Rules

- Timestamps are generated by `now()` on the server using a timezone-aware local datetime converted to an ISO 8601 string with seconds precision.
- The same representation is used for creation, call, and completion times.
- The client does not provide the authoritative timestamps.
- Waiting records are retrieved with SQL ordering by `created_at, id`. The database ID breaks ties when two creation timestamps are equal.
- For the intended single server operating in a stable local timezone, this ordering reflects recorded arrival order. Changing server clock/timezone settings or coordinating independent servers is outside the design assumptions.

### 6.6 Database Connections, Transactions, and Persistence

- `_connect()` opens a new SQLite connection with a five-second SQLite timeout for each repository operation and configures row objects.
- The managed connection commits successful write operations and rolls back failed transactions before being closed.
- Parameterized values are used in the repository's insert, lookup, and update statements.
- A status update and its matching timestamp are written in the same SQL update.
- After committing a status update, the repository reads the updated record in a separate lookup.
- QueueManager protects its business-level check-and-update sequences with its lock. This is not equivalent to placing all queries in a single SQLite transaction.
- Opening the same database path on normal server restart preserves existing records and the SQLite autoincrement sequence.
- A disconnect or error after a transaction commits cannot be assumed to undo an already persisted operation.

---

## 7. Activity and Communication Flow Design

The diagrams below describe the existing operation paths and expected outcomes. GUI/network failure handling is additionally described in Sections 11 and 12.

### 7.1 Obtain a Queue Ticket

**Actor:** Student.

```mermaid
flowchart TD
    A([Start]) --> B["Enter student name and select Take Ticket"]
    B --> C{"Valid trimmed name?"}
    C -- No --> D["Show validation warning"]
    D --> Z([End])
    C -- Yes --> E["Send TAKE_TICKET request"]
    E --> F{"Server request valid?"}
    F -- No --> G["Return structured validation error"]
    G --> H["Display failure feedback"]
    H --> Z
    F -- Yes --> I["Manager acquires queue lock"]
    I --> J["Create WAITING ticket; repository inserts and assigns number"]
    J --> K{"Storage succeeds?"}
    K -- No --> L["Handle database error; return SERVER_ERROR if possible"]
    L --> H
    K -- Yes --> M["Commit and return ticket number, status, creation time"]
    M --> N{"Success response received?"}
    N -- Yes --> O["Display and remember ticket number"]
    O --> Z
    N -- No --> P["Outcome unknown; verify queue before retry"]
    P --> Z
```

### 7.2 Call the Next Ticket

**Actor:** Service Staff.

```mermaid
flowchart TD
    A([Start]) --> B["Enter PIN and select Call Next"]
    B --> C["Send CALL_NEXT"]
    C --> D{"PIN valid?"}
    D -- No --> E["NOT_AUTHORIZED"]
    E --> X["Show failure feedback"]
    X --> Z([End])
    D -- Yes --> F["Manager acquires queue lock"]
    F --> G{"SERVING ticket exists?"}
    G -- Yes --> H["ALREADY_SERVING"]
    H --> X
    G -- No --> I{"WAITING ticket exists?"}
    I -- No --> J["QUEUE_EMPTY"]
    J --> X
    I -- Yes --> K["Select earliest WAITING ticket in FIFO order"]
    K --> L["Update status to SERVING and called_at"]
    L --> M{"Commit succeeds?"}
    M -- No --> N["SERVER_ERROR if response possible"]
    N --> X
    M -- Yes --> O["Return successful response"]
    O --> P["Show success feedback; request updated staff queue"]
    P --> Z
```

The lock covers the check for an existing active ticket, selection, and status update. It is released on method exit, including exception paths.

### 7.3 Complete the Current Service

**Actor:** Service Staff.

```mermaid
flowchart TD
    A([Start]) --> B{"Local active ticket available?"}
    B -- No --> C["Ask user to refresh queue"]
    C --> Z([End])
    B -- Yes --> D{"Staff confirms completion?"}
    D -- No --> Z
    D -- Yes --> E["Send COMPLETE_TICKET with PIN and ticket number"]
    E --> F{"PIN valid?"}
    F -- No --> G["NOT_AUTHORIZED"]
    G --> X["Show failure feedback"]
    X --> Z
    F -- Yes --> H["Manager acquires queue lock"]
    H --> I{"Number has valid format?"}
    I -- No --> J["VALIDATION_ERROR"]
    J --> X
    I -- Yes --> K{"Ticket exists?"}
    K -- No --> L["NOT_FOUND"]
    L --> X
    K -- Yes --> M{"Ticket status is SERVING?"}
    M -- No --> N{"Any SERVING ticket exists?"}
    N -- No --> O["NO_ACTIVE_TICKET"]
    N -- Yes --> P["INVALID_STATUS"]
    O --> X
    P --> X
    M -- Yes --> Q["Update status to DONE and completed_at"]
    Q --> R{"Commit succeeds?"}
    R -- No --> S["SERVER_ERROR if response possible"]
    S --> X
    R -- Yes --> T["Return success"]
    T --> U["Show feedback; refresh staff queue"]
    U --> Z
```

Required field/type checks occur before the manager's number-format and record checks. A missing or non-string ticket_number produces INVALID_REQUEST after PIN authorization. The completion action does not automatically call another ticket.

### 7.4 Retrieve Queue Information

```mermaid
sequenceDiagram
    participant V as Selected View
    participant C as QueueClient
    participant S as QueueServer
    participant M as QueueManager
    participant R as QueueRepository

    V->>C: send_request(GET_QUEUE)
    C->>S: JSON request with role + newline
    alt role is STAFF
        S->>S: Check staff PIN
    else role is STUDENT
        S->>S: Select public projection
    end
    alt Request and authorization are valid
        S->>M: get_queue()
        M->>R: get_all_tickets()
        R-->>M: FIFO ticket records
        M-->>S: Current ticket, waiting records
        S->>S: Select public or staff response fields
        S-->>C: Queue snapshot + newline
        C-->>V: Parsed response dictionary
        V->>V: Present current ticket, count, list
    else Request is rejected
        S-->>C: Structured error response + newline
        C-->>V: Error response
        V->>V: Display error feedback
    end
```

StudentView and DisplayView both use the public branch. StaffView includes a PIN and uses the protected branch. On a successful public response, no student name is required or displayed. The GUI does not hold an ongoing connection after the response.

### 7.5 Check Ticket Status

```mermaid
flowchart TD
    A([Start]) --> B["Enter ticket number; trim and convert to uppercase"]
    B --> C{"Valid ticket number format?"}
    C -- No --> D["Show input warning"]
    D --> Z([End])
    C -- Yes --> E["Send GET_TICKET"]
    E --> F["Server validates request and calls get_position"]
    F --> G{"Ticket found?"}
    G -- No --> H["Return error"]
    H --> Z
    G -- Yes --> I{"Ticket status"}
    I -- WAITING --> J["Calculate queue position and estimated wait"]
    I -- SERVING --> K["Position 0, estimate 0"]
    I -- DONE --> L["Position and estimate are null"]
    J --> M["Return public ticket fields and calculated values"]
    K --> M
    L --> M
    M --> N["Display result; null becomes a dash"]
    N --> Z
```

### 7.6 One-Request Communication Lifecycle

```mermaid
sequenceDiagram
    participant C as QueueClient
    participant S as QueueServer

    C->>S: Open TCP connection
    C->>S: Send UTF-8 JSON + newline
    S->>S: Read, decode, validate and dispatch
    S-->>C: Send JSON response + newline
    S->>S: Close accepted socket
    C->>C: Validate response and close client socket
```

For an incomplete request, disconnection, or timeout, the normal exchange may end without a JSON response. In particular, a mutation request might have committed before its response was lost. Connection failure is therefore different from a confirmed business-rule rejection.

---

## 8. Ticket State Design

### 8.1 State Diagram

```mermaid
stateDiagram-v2
    [*] --> WAITING : TAKE_TICKET succeeds
    WAITING --> SERVING : CALL_NEXT succeeds
    SERVING --> DONE : COMPLETE_TICKET succeeds
    DONE --> [*]
```

The final-state symbol denotes the end of the ticket lifecycle. It does not mean the database record is deleted.

### 8.2 Transition Rules

| Current state | Event | Next state | Condition |
| --- | --- | --- | --- |
| No record | TAKE_TICKET | WAITING | Valid name and successful persistence. |
| WAITING | CALL_NEXT | SERVING | Valid staff PIN, no active ticket, and selected record is earliest WAITING ticket. |
| SERVING | COMPLETE_TICKET | DONE | Valid staff PIN and requested ticket is the active record. |
| WAITING | COMPLETE_TICKET | Unchanged | Rejected. |
| SERVING | CALL_NEXT | Unchanged | Rejected with ALREADY_SERVING. |
| DONE | CALL_NEXT or COMPLETE_TICKET | Unchanged | DONE is not selected by CALL_NEXT and cannot be completed again. |

All authorized transitions are validated through the queue manager. No GUI action directly edits the ticket state in SQLite.

---

## 9. Queue Position and Waiting-Time Design

### 9.1 Position Calculation

`QueueManager.get_position(ticket_number)` retrieves the requested ticket under the manager lock, determines its state, and calculates the result from the current queue snapshot:

| State | Position returned | Estimated minutes returned |
| --- | --- | --- |
| WAITING | One-based index among WAITING tickets in FIFO order | Calculated |
| SERVING | 0 | 0 |
| DONE | None (JSON null) | None (JSON null) |

The index is not the database ID, and it does not include completed tickets.

### 9.2 Estimated Waiting Time

The default value of `average_service_minutes` is 5. For a WAITING ticket:

```text
estimated_wait_minutes =
    (position - 1 + serving_count) * average_service_minutes
```

`serving_count` is 1 if there is a SERVING ticket, otherwise 0. SERVING and DONE follow the special cases in Section 9.1.

Example with one active ticket and two waiting tickets:

| Ticket | Status | Position | Serving count | Estimated wait |
| --- | --- | ---: | ---: | ---: |
| Q0001 | SERVING | 0 | — | 0 min |
| Q0002 | WAITING | 1 | 1 | 5 min |
| Q0003 | WAITING | 2 | 1 | 10 min |

The calculation is an estimate based on a fixed service duration, not an observation of the remaining service time. The GUI displays the server's returned estimate, rather than recalculating queue position locally.

---

## 10. User Interface Design

### 10.1 Application Shell

The desktop interface uses a common application header, sidebar, main content region, and footer. The default window is 1000 × 650 pixels, with a minimum size of 820 × 520 pixels in the supplied code.

The sidebar provides three pages: `Mahasiswa`, `Petugas`, and `Display Antrean`. The Student Dashboard is the default page. Navigation changes the current page by constructing a new view after destroying the previous content. This means view-local state such as staff PIN input is recreated on navigation; the shell's last student ticket number remains available in memory.

### 10.2 Student Dashboard

| Component | Implemented design |
| --- | --- |
| Student name input | Collects the name for TAKE_TICKET. |
| Ambil Nomor | Submits a ticket creation request. |
| Ticket number result | Shows the returned number and status feedback. |
| Ticket number input | Accepts a number for GET_TICKET; last assigned number is pre-filled while the application remains open. |
| Cek Status | Retrieves status, position, and estimated wait. |
| Queue information | Shows current ticket, waiting count, and waiting ticket numbers. |
| Refresh | Sends GET_QUEUE with role STUDENT. |
| Connection status | Shared application footer and operation error dialogs. |

Conceptual wireframe (English annotations; application labels are in Indonesian):

```text
+-------------------------------------------------------------------+
| AntriKampus                                                       |
+----------------+--------------------------------------------------+
| Menu           | Student Dashboard                                |
| > Mahasiswa    | +---------------------+ +-----------------------+ |
|   Petugas      | | Take Queue Ticket   | | Check Ticket          | |
|   Display      | | Name [___________]  | | Number [Q0003____]    | |
|                | | [Take Ticket]       | | [Check Status]        | |
|                | | Ticket: Q0003       | | WAITING / 2 / 10 min  | |
|                | +---------------------+ +-----------------------+ |
|                | +----------------------------------------------+ |
|                | | Queue Information          [Refresh]         | |
|                | | Current: Q0001   Waiting: 2                  | |
|                | | Q0002                                        | |
|                | | Q0003                                        | |
|                | +----------------------------------------------+ |
+----------------+--------------------------------------------------+
| Last communication status                                        |
+-------------------------------------------------------------------+
```

### 10.3 Staff Dashboard

| Component | Implemented/intended design |
| --- | --- |
| PIN Petugas | Masked PIN input; the server validates it for each protected request. |
| Refresh | Sends staff GET_QUEUE with the PIN. |
| Sedang Dilayani | Shows the current ticket number and student name. |
| Panggil Berikutnya | Sends CALL_NEXT. |
| Selesaikan | Confirms then sends COMPLETE_TICKET for the displayed active number. |
| Waiting table | Treeview with ticket number, student name, and status columns. |
| Waiting count | Shows the waiting count returned by the server. |
| Connection status | Shared footer and operation dialogs. |

Conceptual wireframe:

```text
+-------------------------------------------------------------------+
| AntriKampus                                                       |
+----------------+--------------------------------------------------+
| Menu           | Staff Dashboard                                  |
|   Mahasiswa    | PIN [**************]             [Refresh]       |
| > Petugas      | +----------------------------------------------+ |
|   Display      | | Current ticket: Q0001 - Andi                 | |
|                | | [Call Next]    [Complete]                    | |
|                | +----------------------------------------------+ |
|                | Waiting Queue                                    |
|                | Ticket Number | Student Name | Status           |
|                | Q0002         | Budi         | WAITING          |
|                | Q0003         | Citra        | WAITING          |
|                | Waiting count: 2                                 |
+----------------+--------------------------------------------------+
| Last communication status                                        |
+-------------------------------------------------------------------+
```

The table is intended to display the server result in the UI; visibility of the tree must be verified on the supplied implementation because of the layout issue in Section 16.2.

### 10.4 Public Queue Display

| Component | Implemented/intended design |
| --- | --- |
| Current ticket card | Prominent current ticket number or a dash when no ticket is active. |
| Waiting count card | Count of waiting tickets. |
| Waiting list | Scrollable list of ticket numbers in FIFO order. |
| Refresh | Manually requests GET_QUEUE with role STUDENT. |
| Information/status | Shows feedback about retrieval and empty queue; failure-state behavior requires the repair noted in Section 16.2. |

Conceptual wireframe:

```text
+-------------------------------------------------------------------+
| AntriKampus                                                       |
+----------------+--------------------------------------------------+
| Menu           | Public Queue Display                [Refresh]   |
|   Mahasiswa    | +----------------------+ +---------------------+ |
|   Petugas      | | CURRENTLY SERVING    | | WAITING COUNT       | |
| > Display      | |       Q0001          | |          2          | |
|                | +----------------------+ +---------------------+ |
|                | Waiting Queue                                    |
|                | Q0002                                            |
|                | Q0003                                            |
|                | Last refresh feedback                            |
+----------------+--------------------------------------------------+
| Last communication status                                        |
+-------------------------------------------------------------------+
```

The display does not expose student names, provide ticket mutation controls, request a staff PIN, or require a separate DISPLAY protocol role. In the present code it does not refresh automatically.

### 10.5 Visual Guidelines and Shared Styles

The existing `Theme` uses the following base colors and component-specific values.

| Style role | Value |
| --- | --- |
| Primary | #14213D |
| Secondary | #3B82F6 |
| Background | #F8FAFC |
| Surface | #FFFFFF |
| Text | #1E293B |
| Muted text | #64748B |
| Border | #E2E8F0 |
| Primary button | #1D4ED8 |
| Button hover | #1E40AF |
| Success | #16A34A |
| Warning | #F59E0B |
| Danger | #DC2626 |
| Connection status success text | #166534 |
| Connection status warning text | #92400E |
| Connection status error text | #B91C1C |

The primary font family is Segoe UI. The title size is 22 points, card headings are 16 points, body text is 11 points, small labels are 10 points, and the prominent display ticket font is 40 points.

---

## 11. Error Handling Design

### 11.1 Error Categories

| Category | Example | Expected handling |
| --- | --- | --- |
| Input | Empty name, invalid ticket format | Reject before sending where possible; authoritative validation on server. |
| Protocol | Malformed JSON, wrong field type, unknown command | Server returns a structured error if a response is possible; client handles invalid response framing or envelope. |
| Authorization | Missing or incorrect staff PIN | NOT_AUTHORIZED; do not return staff-only data. |
| Business rule | A ticket already being served | ALREADY_SERVING; do not create a second active record. |
| Business rule | No waiting ticket | QUEUE_EMPTY when no ticket is active and none is waiting. |
| Data | Ticket is not present | NOT_FOUND. |
| Internal / database | Database write fails | Log internal detail and return SERVER_ERROR if possible; no success claim before commit. |
| Network | Server unavailable, mid-request disconnect, timeout | Close resources, provide feedback, and allow a later request. |
| Response uncertainty | Connection drops after a mutation is sent | Do not assume the operation failed or succeeded; inspect state before retrying. |

Server-side error codes belong to the wire contract. ClientConnectionError and ClientProtocolError are local exception types. A server error response and an exception raised because no valid response was received are not the same event.

### 11.2 Server and Client Failure Handling

- The server reads until the message delimiter or failure; an incomplete request that disconnects without exceeding the size limit is not dispatched.
- QueueError is converted to a structured response with `ok: false`, `error`, and `message`.
- Unexpected request-processing exceptions are logged and converted to a generic SERVER_ERROR response, if possible.
- Socket timeouts or disconnects may prevent any response from being delivered; the handler logs the problem and exits its socket context.
- Client socket operations use a default timeout of five seconds, not a guaranteed five-second total elapsed deadline for every possible multi-chunk exchange.
- Views should distinguish communication failure from an explicit refusal by the server and should avoid presenting stale data as a newly retrieved result.
- In the present code, worker exception handlers often catch Exception generically. This means some protocol failures may be presented to the user as connection failures; see Section 16.2.

### 11.3 Connection Status and Server/Client Down Behavior

This design deliberately uses short-lived TCP connections. A label such as "Server terhubung" indicates a recent successful exchange, not a continuous connection. The UI detects server unavailability when an attempted request fails; it does not run a background PING or periodic heartbeat. PING remains available as a protocol health check for testing or explicit diagnostic requests.

A disconnected client is detected while its handler is reading or writing a request, or when a socket timeout occurs. If the client closes when it has no active connection, the server does not maintain a session to detect. Such a closure does not prevent other clients from connecting.

The GUI should allow new requests or manual Refresh after the server recovers. A previous successful view is merely a snapshot until another request succeeds.

### 11.4 Deterministic Completion Error Precedence

For COMPLETE_TICKET, the supplied server/manager implementations follow this order:

| Order | Condition | Result |
| ---: | --- | --- |
| 1 | Invalid or missing staff PIN | NOT_AUTHORIZED |
| 2 | Missing or non-string ticket_number | INVALID_REQUEST |
| 3 | Invalid ticket-number format | VALIDATION_ERROR |
| 4 | Valid-format ticket not found | NOT_FOUND |
| 5 | Ticket exists but is not SERVING, and no SERVING ticket exists | NO_ACTIVE_TICKET |
| 6 | Ticket exists but is not SERVING, and another SERVING ticket exists | INVALID_STATUS |
| 7 | Ticket is SERVING | Update to DONE and return success if processing succeeds. |

The protocol and test plan should use this deterministic order when they are revised.

### 11.5 Privacy and Security Constraints

- Server-side PIN validation is performed for protected commands, using `hmac.compare_digest` for the configured and supplied values.
- The client PIN entry is masked visually; masking is not network encryption.
- The server uses public response projections containing ticket number and status and a staff projection containing student name when required.
- The real staff PIN is supplied through an environment variable and should not appear in source code or test evidence.
- TCP is unencrypted. Use only a trusted LAN and fictional data for demonstration. The server is not intended to be exposed publicly.
- No per-user login session, TLS, or production-grade access management is implemented.

---

## 12. Concurrency Design

### 12.1 Server Thread-per-Connection Model

```mermaid
flowchart TB
    A["QueueServer accept loop"]
    A --> B["Handler thread A"]
    A --> C["Handler thread B"]
    A --> D["Handler thread C"]
    B --> M["Shared QueueManager"]
    C --> M
    D --> M
    M --> L["One threading.Lock around critical operations"]
    L --> P["SQLiteQueueRepository"]
    P --> DB[("SQLite database")]
```

The listener accepts concurrent client connections and starts a daemon thread for each accepted socket. Each handler processes one request and then exits. The listening loop periodically checks its running flag; a handler failure is normally isolated from other requests.

### 12.2 Critical Sections and Snapshot Reads

| Method | Current lock usage | Reason |
| --- | --- | --- |
| create_ticket | Holds the lock while saving the newly created record. | Serialize manager-controlled creation. |
| call_next | Holds the lock over active-ticket check, FIFO selection, and update. | Prevent two requests from both promoting a ticket to SERVING. |
| complete_ticket | Holds the lock over lookup, state check, and update. | Prevent repeated or conflicting transitions. |
| get_queue | Holds the lock while loading all tickets, then derives the current/waiting lists from the retrieved records. | Return a coherent snapshot of manager-controlled state. |
| get_position | Holds the lock over lookup, waiting order, and active-ticket checks. | Use consistent values for position and estimate. |
| get_ticket | Does not acquire an independent lock; it is used within the above locked operations where needed. | Prevent nested acquisition of the non-reentrant lock. |

The application-level lock protects operations performed through one QueueManager instance in one server process. The SQLite connection is separately managed per repository operation; the design does not claim safe coordination across independent server processes writing to the same database.

### 12.3 Concurrent Request Example

Two clients may send CALL_NEXT while there is no SERVING ticket and one or more waiting tickets.

1. The first handler acquires the manager lock and verifies that no ticket is being served.
2. It selects the earliest WAITING ticket, updates it to SERVING, and releases the lock.
3. The second handler enters the protected section only after the first has exited.
4. The second handler now observes a SERVING ticket and returns ALREADY_SERVING.

This prevents the specific race condition under the intended architecture. Concurrent creation uses the repository's transactional unique-number allocation. Actual correctness under concurrent load must still be demonstrated through testing.

### 12.4 GUI Worker and Main-thread Coordination

The three GUI views use background daemon threads for socket communication rather than performing potentially blocking socket calls in a normal Tkinter button callback.

```mermaid
sequenceDiagram
    participant UI as Tkinter Main Thread
    participant W as Worker Thread
    participant C as QueueClient
    participant Q as Thread-safe Queue

    UI->>UI: Validate input; disable relevant controls
    UI->>W: Start request worker
    W->>C: send_request(request)
    C-->>W: Response or exception
    W->>Q: Put result
    loop Result not yet available
        UI->>Q: Try get_nowait via after(50)
    end
    Q-->>UI: Success flag and response data
    UI->>UI: Re-enable controls; update GUI or show feedback
```

The worker thread does not directly modify Tkinter widgets. The event thread uses `after(50, ...)` to check the result queue and update the UI. This 50 ms interval polls an in-process result queue; it is not a periodic network refresh. StaffView and DisplayView maintain an explicit busy flag; StudentView disables its action/navigation buttons while a request is pending.

DisplayView additionally tracks its scheduled callback so it can cancel it on destruction. Concurrency responsiveness and failure-path behavior should be demonstrated through GUI tests rather than inferred solely from code.

---

## 13. Design-to-Protocol Mapping

The six command names are unchanged. The public Queue Display is another caller of GET_QUEUE, not a new command.

| Command | Request fields after cmd | Server handling | Primary GUI / use |
| --- | --- | --- | --- |
| PING | None | Return `ok: true` and `reply: "PONG"`. | Protocol test or explicit health check; no automatic GUI heartbeat. |
| TAKE_TICKET | name | require_text, manager.create_ticket, public projection + created_at. | StudentView.take_ticket |
| GET_QUEUE | role; staff_pin if STAFF | Validate role; check PIN only for STAFF; manager.get_queue(); project records and count. | StudentView, StaffView, DisplayView |
| GET_TICKET | ticket_number | require_text; manager.get_position(ticket_number); public projection + position and estimated_wait_minutes. | StudentView.check_ticket |
| CALL_NEXT | staff_pin | Check PIN; manager.call_next(); authorized staff projection + called_at. | StaffView.call_next |
| COMPLETE_TICKET | staff_pin, ticket_number | Check PIN and input; manager.complete_ticket(); public ticket projection + completed_at. | StaffView.complete_ticket |

### 13.1 Response Contract Summary

A successful response has a boolean `ok: true` and the command-specific fields below.

| Command | Successful response fields in addition to ok |
| --- | --- |
| PING | reply |
| TAKE_TICKET | ticket_number, status, created_at |
| GET_QUEUE | current_ticket, waiting_count, waiting_tickets |
| GET_TICKET | ticket_number, status, position, estimated_wait_minutes |
| CALL_NEXT | ticket_number, status, customer_name, called_at |
| COMPLETE_TICKET | ticket_number, status, completed_at |

Public ticket summaries contain `ticket_number` and `status`. Staff queue summaries additionally contain `customer_name`. For an empty waiting queue, `waiting_tickets` is an empty array and `waiting_count` is 0; when no ticket is being served, `current_ticket` is null.

A structured error response contains boolean `ok: false`, a stable `error` code, and a human-readable `message`. In the actual backend, missing or incorrectly typed string fields are rejected as INVALID_REQUEST; an unrecognized string role or an incorrectly formatted ticket number is rejected as VALIDATION_ERROR. PIN failures use NOT_AUTHORIZED.

### 13.2 Framing and Configuration

- Transport: TCP over IPv4 in the default server configuration.
- Encoding: UTF-8 JSON, one object per message, terminated by newline.
- Maximum request payload: 4096 bytes before the delimiter; the backend enforces the same specified limit.
- Maximum client response payload: 1 MiB before the delimiter.
- Default port: 5050.
- Default socket timeout: 5 seconds.
- One connection is used per request and response.

Detailed examples, command-specific schemas, and error definitions are maintained in `protocol.md`. This design describes the observed implementation while the protocol document is awaiting its own consistency revision.

---

## 14. Design-to-Requirements Mapping

The following mapping retains all PRD v1.1 requirement identifiers and includes F12 for the existing public display.

| PRD requirement | Design reference | Main implementation |
| --- | --- | --- |
| FR-01 / F01 Obtain Queue Ticket | Sections 4, 5, 7.1, 6.4 | StudentView → QueueClient → QueueServer → QueueManager → QueueRepository |
| FR-02 / F02 View Queue Information | Sections 4, 7.4, 10 | Three views, QueueServer.process (GET_QUEUE), QueueManager.get_queue |
| F08 Refresh Queue | Sections 7.4, 10, 11.3 | Each view's refresh_queue method |
| F12 Public Queue Display | Sections 4, 5.3J, 7.4, 10.4 | DisplayView using GET_QUEUE / STUDENT |
| FR-03 / F03, F04, F05 Check Ticket, Position, Estimate | Sections 7.5, 9 | StudentView, QueueManager.get_position |
| FR-04 / F06 Call Next | Sections 7.2, 8, 12 | StaffView, QueueServer, QueueManager.call_next |
| FR-05 / F07 Complete Ticket | Sections 7.3, 8, 11.4, 12 | StaffView, QueueServer, QueueManager.complete_ticket |
| FR-06 / F09 Data Persistence | Section 6 | SQLiteQueueRepository and SQLite |
| FR-07 / F10 Error and Connection Handling | Sections 7.6, 11, 12.4 | QueueClient, QueueServer, and GUI result handlers |
| F11 Multi-client Support | Sections 3, 12 | QueueServer handler threads and shared QueueManager |

| Non-functional requirement | Relevant design / validation |
| --- | --- |
| NFR-01 Performance | Short-lived request–response exchanges; measure normal LAN latency against the 1-second target in the test plan. |
| NFR-02 Concurrent Access | Thread-per-connection model, application lock, and transactions; evaluate at least 10 concurrent clients. |
| NFR-03 Reliability | Handler-level failure handling and GUI error feedback; test server and client down cases. |
| NFR-04 Persistence | SQLite schema and normal restart using the same database. |
| NFR-05 Usability | Three-page navigation, readable ticket information, and feedback; verify with GUI/usability testing. |
| NFR-06 Access Control | PIN validation for every protected command. |
| NFR-07 Privacy | Role-specific response projections and read-only public display. |
| NFR-08 Maintainability | Layer boundaries, interface contracts, repository abstraction, and documented responsibilities. |

Performance targets and test outcomes are not demonstrated by architecture diagrams. Evidence must be collected using `test_plan.md` and recorded in the final evaluation.

---

## 15. Baseline Design Decisions

1. One server process and one shared QueueManager instance own queue state.
2. Client views consume server data through QueueClient and do not directly access database or business objects.
3. Six existing JSON commands form the communication contract.
4. One TCP connection is used per request/response, with newline framing.
5. The public Queue Display reuses the STUDENT information contract.
6. Queue order follows creation time and database ID.
7. A single ticket may be SERVING at any time under the intended architecture.
8. Allowed ticket progression is WAITING → SERVING → DONE.
9. PIN authorization is checked by the server for each protected operation.
10. Public information excludes student names.
11. The manager coordinates concurrent queue operations, and the repository manages SQLite connections and write transactions.
12. GUI communication uses workers and main-thread result processing.
13. Queue refresh is on demand, except the follow-up refresh triggered by successful staff actions.
14. Connection feedback represents the most recent communication, not real-time monitoring or a session.
15. Persistence is retained using the same SQLite database path after normal restart.

Changes that affect these decisions should be reviewed by the team and reflected consistently in the requirements, design, protocol, source code, and test cases.

---


**End of Document — AntriKampus System Design Document v1.1**
