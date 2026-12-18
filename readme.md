# AntriKampus

AntriKampus is a desktop queue management application for campus administrative services. Students obtain queue tickets and check their status, service staff call and complete tickets, and a public display presents the current ticket and waiting queue without revealing student names.

Developed by: Irsyad Akbar (5025251243) & Mochammad Raja Defana (5025251251)

## 1. Features

| View | Available functions |
| --- | --- |
| Student Dashboard (Mahasiswa) | Take a ticket, check its status and estimated waiting time, and refresh public queue information. |
| Staff Dashboard (Petugas) | Enter the staff PIN, refresh the authorized queue, call the next waiting ticket, and complete the current service. |
| Public Queue Display (Display Antrean) | View the current ticket, the number of waiting tickets, and waiting ticket numbers in FIFO order. No PIN is required. |

The server assigns unique ticket numbers, such as `Q0001`, and applies first-in, first-out (FIFO) queue ordering. A ticket progresses through `WAITING → SERVING → DONE`. Only one ticket can be served at a time. Queue records are persisted in SQLite on the server and are retained across normal restarts when the same database is used.

All three dashboards are available through the same desktop client. The Public Queue Display is a read-only view using the public student protocol role, not a separate authenticated role.

**Current scope:** one service counter, manual refresh, and a trusted local network. There is no automatic daily reset, push notification, individual user account, or automatic promotion to the next ticket.

## 2. System requirements

| Requirement | Description |
| --- | --- |
| Python | Python 3.12 is the tested version family (Python 3.12.11 on Windows 11). |
| GUI | Tkinter and Tcl/Tk must be installed for graphical clients. |
| Database | Python's built-in `sqlite3` module; no external database service is needed. |
| Networking | TCP/IP; port 5050 must be available on the server. A trusted LAN is required for use across computers. |
| Dependencies | The application uses Python standard-library modules; no third-party pip packages are required. |
| Storage | The server must have write access to its working directory to create and update the SQLite database. |

The following instructions use Windows PowerShell, the environment used in the team's reported tests. The Python application is not inherently tied to PowerShell, but other operating systems and installation methods have not been verified by those tests.

## 3. Installation

1. Download the project source from the team's public GitHub repository, or extract the submitted ZIP archive.
2. Open PowerShell and change to the project root (the directory containing `run_server.py` and `run_client.py`).

   Example, when the project is in Downloads:

   ```powershell
   cd "$HOME\Downloads\antrikampus"
   ```

3. Check the Python interpreter and the GUI installation:

   ```powershell
   python --version
   python -m tkinter
   ```

   The second command should open a small Tkinter demonstration window. Close it before continuing. If Tkinter is unavailable, install or select a Python distribution with Tcl/Tk support and repeat the check.

4. Verify that SQLite support is available:

   ```powershell
   python -c "import sqlite3; print(sqlite3.sqlite_version)"
   ```

No separate installation or configuration of a SQL server or database schema is required. AntriKampus initializes its SQLite table automatically during server startup.

## 4. Quick start: run on one computer

### 4.1 Start the server

In the first PowerShell terminal, from the project root, run:

```powershell
$env:ANTRIKAMPUS_STAFF_PIN = "demo-pin"
python run_server.py
```

`demo-pin` is an example for local demonstration only. Choose a separate test PIN when appropriate and do not commit a real PIN to the repository.

The server listens on TCP port `5050` and logs messages in the terminal. Keep this terminal open while using the application. The database file `antrikampus.db` is created if it does not already exist, in the server process's current working directory.

### 4.2 Start the client

Open another PowerShell terminal, change to the same project directory, and run:

```powershell
python run_client.py --host 127.0.0.1 --port 5050
```

The client initially displays the Student Dashboard. The connection indicator initially says **Belum terhubung** (not yet connected). Select **Refresh** or perform another valid request to establish communication. Each operation uses its own connection; startup does not depend on a persistent session.

Start additional client windows with the same command if you want to use the student, staff, and public display views simultaneously. Each window communicates with the same server.

### 4.3 Client options

| Option | Default | Purpose |
| --- | --- | --- |
| `--host` | `127.0.0.1` | Server address or hostname. |
| `--port` | `5050` | Server TCP port. The standard server entry point uses 5050. |
| `--timeout` | `5.0` | Socket timeout in seconds; must be greater than zero. |
| `--preview` | Off | Launch the GUI without a configured socket client, for layout preview only. Queue operations do not access a real server or create real tickets in this mode. |

Example:

```powershell
python run_client.py --host 127.0.0.1 --port 5050 --timeout 5
```

### 4.4 Stop the application

Close the client window normally. To stop the server, press **Ctrl+C** in its terminal. Restarting the server using the same working directory and database retains its records. Clients can attempt another request after the server is available again; automatic retry and continuous connection monitoring are not provided.

## 5. Run on a local-area network (LAN)

AntriKampus can be deployed with the server on one computer and clients on other computers connected to the same trusted LAN.

```mermaid
flowchart LR
    S["Server computer<br/>QueueServer port 5050"]
    DB[("SQLite<br/>antrikampus.db")]
    A["Student client"]
    B["Staff client"]
    C["Public display client"]
    A <-->|TCP / JSON| S
    B <-->|TCP / JSON| S
    C <-->|TCP / JSON| S
    S <--> DB
```

1. Ensure the computers are connected to the same trusted Wi-Fi or Ethernet network.
2. On the server computer, execute the server startup commands in Section 4.1.
3. Find the server computer's active network adapter IPv4 address:

   ```powershell
   ipconfig
   ```

4. From each client computer, open the project root and run the client using the server's address. Replace the example private address `192.168.1.10` with the actual server address.

   ```powershell
   python run_client.py --host 192.168.1.10 --port 5050
   ```

5. If the connection is blocked, check the server's firewall settings and permit the applicable inbound TCP port 5050 on the trusted private network only, with the network owner's approval. Do not disable the firewall or expose the port to the public Internet.
6. Select **Refresh** on a client. Confirm that the connection indicator shows **Server terhubung** (server connected).
7. On the staff client, select **Petugas**, enter the PIN configured on the server, and select **Refresh**.

The clients do not need a copy of the server database. All ticket operations are handled by the central server.

The LAN deployment procedure is provided for installation and distributed testing. The reported performance tests were conducted on loopback, not on separate LAN devices.

## 6. User guide

The current GUI uses Indonesian labels. The following instructions give both the original labels and their English meanings.

### 6.1 Student Dashboard — Mahasiswa

**Take a ticket**

1. Select **Mahasiswa** on the navigation sidebar.
2. Enter a student name in **Nama mahasiswa** (Student name). The trimmed name must contain 1–50 characters.
3. Select **Ambil Nomor** (Take Ticket).
4. Record the server-generated ticket number displayed under **Nomor antrean Anda** (Your queue number).

A successfully created ticket has status `WAITING`. Its number is also filled into the current session's ticket lookup field. Keep a copy of the number: session memory is not a permanent login or account.

**Check ticket status**

1. Enter a ticket number, such as `Q0001`, in **Nomor tiket** (Ticket number).
2. Select **Cek Status** (Check Status).
3. Read its status, position, and estimated waiting time.

| Status | Meaning | Position and estimate |
| --- | --- | --- |
| `WAITING` | The student has not been called yet. | Position starts at 1; the estimated waiting time depends on the number of tickets ahead and whether a ticket is currently being served. |
| `SERVING` | The ticket is being served. | Position 0 and estimated wait 0 minutes. |
| `DONE` | The service has been completed. | Position and estimated wait are not applicable, displayed as a dash. |

The server uses an assumed average service duration of five minutes per ticket. For example, a waiting student at position 2 with an active serving ticket has an estimated wait of 10 minutes. This is an estimate, not a guaranteed appointment or a countdown.

**Refresh public queue information**

Select **Refresh** under **Informasi Antrean** (Queue Information). The application shows the currently served ticket, waiting count, and waiting ticket numbers. Public information does not include customer names.

### 6.2 Staff Dashboard — Petugas

1. Select **Petugas** on the sidebar.
2. Enter the PIN configured by the server operator.
3. Select **Refresh** to retrieve the authorized queue.

The Staff Dashboard shows waiting ticket numbers, student names, statuses, the number of waiting tickets, and the active student when applicable. Incorrect PINs are rejected by the server. Changing the PIN clears previously retrieved staff queue information.

**Call the next ticket**

1. Select **Panggil Berikutnya** (Call Next).
2. The server chooses the first waiting ticket in FIFO order and changes it to `SERVING`.
3. The dashboard automatically requests updated staff queue information after success. Confirm the active ticket displayed.

If the queue is empty, no ticket is called. If another ticket is already serving, finish the current ticket before calling the next one.

**Complete a ticket**

1. Verify that the active ticket is correct. Select **Refresh** if the displayed information needs updating.
2. Select **Selesaikan** (Complete).
3. Confirm the operation in the dialog.
4. The active ticket becomes `DONE`. The next waiting ticket is not promoted automatically.
5. Select **Panggil Berikutnya** again when ready to serve another student.

For an uncertain result following a communication failure, refresh the queue and verify the actual state before repeating a mutation.

### 6.3 Public Queue Display — Display Antrean

1. Select **Display Antrean** in a client window.
2. Select **Refresh**.
3. Read the current ticket, waiting count, and waiting ticket numbers.

This view does not require a staff PIN. It does not display student names or permit staff queue mutations. When no ticket is currently being served, the current number is shown as a dash. When no tickets are waiting, the list indicates that the queue is empty.

A public display is updated manually when **Refresh** is selected; it does not receive automatic updates from the server.

### 6.4 Example workflow

The following is an illustrative sequence with fictional names and ticket numbers. Actual ticket numbers depend on the existing database.

| Step | Action | Expected result |
| --- | --- | --- |
| 1 | Student A takes a ticket. | Student A receives `Q0001` (or the next generated number), status WAITING. |
| 2 | Student B takes a ticket. | Student B receives the next unique number. Both join the waiting queue. |
| 3 | Staff enters the correct PIN and refreshes. | Both waiting tickets appear with staff-authorized names. |
| 4 | Staff selects Call Next. | The earliest waiting ticket becomes SERVING. |
| 5 | Student A checks status; public display refreshes. | Student A is SERVING; the public view shows the current ticket number and remaining waiting queue without names. |
| 6 | Staff confirms Complete. | Student A becomes DONE; no ticket is automatically promoted. |
| 7 | Staff calls the next ticket. | Student B becomes SERVING. |

## 7. Architecture and project structure

The GUI sends newline-delimited UTF-8 JSON requests over TCP. The server validates requests, checks staff authorization, and delegates queue operations to the business logic layer. The queue manager coordinates queue state with a lock, while the SQLite repository handles database access.

The server is the authoritative source of queue state. Clients do not access SQLite directly. A request opens one TCP connection, sends one JSON request, receives one JSON response, and closes the connection. Network requests in the GUI are performed in worker threads so that normal UI event handling can continue.

```text
antrikampus/
├── data/                 # Repository interface and SQLite implementation
├── docs/                 # Project specifications and test plan
│   ├── PRD.md
│   ├── design.md
│   ├── protocol.md
│   └── test_plan.md
├── gui/                  # Tkinter application and view classes
├── logic/                # QueueManager and queue business rules
├── model/                # Ticket data model
├── network/              # TCP client, TCP server, JSON protocol
├── tests/                # Unit, stub, integration and concurrency tests
├── run_client.py         # Client application entry point
├── run_server.py         # Server entry point
├── test_gui_e2e.py       # Supplementary real-server and GUI regression suite
├── .gitignore
└── README.md
```

The runtime database `antrikampus.db`, caches and generated output logs are not application source files. Keep real customer data and operational credentials out of the public repository.

### Communication protocol summary

| Command | Purpose | PIN required |
| --- | --- | --- |
| `PING` | Check server availability. | No |
| `TAKE_TICKET` | Create a new waiting ticket using a student name. | No |
| `GET_QUEUE` | Retrieve public or staff-authorized queue information. | Staff role only |
| `GET_TICKET` | Retrieve public ticket status, position, and estimated wait. | No |
| `CALL_NEXT` | Call the earliest waiting ticket. | Yes |
| `COMPLETE_TICKET` | Complete the active ticket. | Yes |

Refer to [docs/protocol.md](docs/protocol.md) for the exact request/response fields, framing, error codes, and validation rules.

## 8. Test execution and performance

### 8.1 Existing automated tests

From the project root, execute:

```powershell
python -m unittest discover -s tests -t . -p "test_*.py" -v
```

The existing tests exercise queue management, repository persistence, protocol behavior, client communication with stubs/mocks, and concurrency. Test fixtures use temporary SQLite databases where needed; a separate running production server is not necessary.

### 8.2 Supplementary real-server and GUI regression tests

Run the supplementary script from the project root on a graphical desktop:

```powershell
python -c "import gc, runpy; gc.disable(); runpy.run_path('test_gui_e2e.py', run_name='__main__')"
```

The command temporarily disables automatic garbage collection for this test process to avoid a Tkinter teardown issue observed during repeated window creation in automated tests. It does not alter application settings.

The supplementary runner uses the actual QueueClient, QueueServer, temporary SQLite database, and Tkinter widgets. It selects ephemeral loopback ports, intercepts modal dialog responses, and produces `gui_test_results.txt`. No manually started server or real student data is required.

### 8.3 Reported results

| Execution | Methods passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| AUT-01 — original automated suite | 28/28 | 0 | 4.587 s |
| AUT-02 — initial supplementary suite | 11/13 | 2 | 18.693 s |
| AUT-03 — supplementary regression after GUI fixes | 13/13 | 0 | 18.862 s |

The two initially failing GUI scenarios concerned staff table visibility and display handling of a server outage. Both passed the same targeted automated tests after the reported fixes. The test runs used Python 3.12.11; AUT-02 and AUT-03 reported Windows 11 and Git HEAD `c29608eae23aae58f4f2cbd8199716700d09c61f` with modified tracked GUI and documentation files. The results do not establish that the unmodified HEAD alone reproduces the final behavior.

### 8.4 Performance criteria

| Criterion | Target / expected behavior | Evidence available |
| --- | --- | --- |
| Normal LAN request latency | At most 1,000 ms (NFR-01). | Latest loopback diagnostic: 20/20 successful requests; mean 11.649 ms and maximum 22.420 ms. Separate-device LAN measurement is pending. |
| Concurrent client access | At least 10 concurrent clients in a controlled scenario without compromising queue consistency (NFR-02). | The original automated tests used ten workers; 30 returned ticket numbers were unique, and only one concurrent Call Next attempt succeeded. Broader acceptance assertions remain pending. |
| Queue persistence | Retain records across a normal restart using the same database (NFR-04). | Repository persistence checks and selected actual server stop/restart checks passed. |
| Reliability | One disconnected client must not stop other operations (NFR-03). | A real server client-disconnect test passed; selected GUI outage and recovery tests passed after the fix. |
| Privacy | Public responses omit student names (NFR-07). | Selected real protocol, client and GUI checks passed. |

**Latest loopback benchmark (AUT-03):** 20 sequential GET_QUEUE requests; minimum 1.174 ms, mean 11.649 ms, maximum 22.420 ms, and zero successful responses above 1,000 ms. This is an end-to-end request/response measurement, not the full suite duration, student waiting-time estimate, GUI rendering time, or proof of LAN performance.

See [docs/test_plan.md](docs/test_plan.md) for the complete test matrix, evidence, regression history, and remaining acceptance scenarios. The latest reported results show 41 successful automated test methods across two separate test suites. Additional acceptance activities, including LAN and usability testing, are documented separately in the test plan. Keep separate logs for the original run and the retest so the tested changes can be traced.

## 9. Troubleshooting

| Symptom | Likely cause | Recommended action |
| --- | --- | --- |
| `python` is not recognized. | Python is not installed or is not on PATH. | Select or install the intended Python interpreter, reopen the terminal, and check `python --version`. |
| `ModuleNotFoundError` for Tkinter or a Tcl/Tk error. | The selected Python distribution lacks working GUI support or no graphical desktop is available. | Use a Python installation with Tcl/Tk support and verify it using `python -m tkinter`. Run GUI tests on a graphical desktop. |
| `can't open file` or missing project modules. | Incorrect working directory or file placement. | Open the project root. Preserve the package folders. Place `test_gui_e2e.py` in the root, not inside `tests/`. |
| Server exits with a PIN configuration message. | The `ANTRIKAMPUS_STAFF_PIN` environment variable was not set in the terminal that launches the server. | Set the variable in the same terminal before running `run_server.py`. |
| Server reports that the address is already in use. | Another process is listening on port 5050. | Stop the conflicting server instance if it belongs to you, or coordinate port changes in the project configuration. The default server has no command-line port option. |
| `Belum terhubung` immediately after opening a client. | No operation has been attempted yet. | Select Refresh or another valid operation. This initial label alone does not mean that the server is down. |
| `Server tidak dapat dihubungi` or a connection error. | Server unavailable, incorrect address/port, firewall, or network timeout. | Check that the server terminal is running, verify the address and port, and retry a read-only Refresh after recovery. |
| Client on a second computer cannot connect. | Client uses 127.0.0.1, wrong server IP, network isolation or firewall. | Use the server computer's actual LAN IPv4 address and verify port 5050 access on the trusted private network. |
| Staff request rejected / NOT_AUTHORIZED. | The supplied PIN is incorrect. | Enter the PIN set on the server. Refresh again. |
| `QUEUE_EMPTY` / no ticket available. | No ticket is waiting. | Wait for a student to take a ticket and refresh the queue. |
| `ALREADY_SERVING` / next ticket cannot be called. | An existing ticket is currently serving. | Refresh, confirm the active ticket, complete it, and then call the next one. |
| `NOT_FOUND` when checking a ticket. | Invalid or nonexistent ticket number in the active database. | Check the number and whether the server is using the intended database file. |
| Ticket status appears unchanged. | The displayed snapshot is from the previous successful request. | Select Refresh or Check Status again. If the previous request failed, treat the old data as stale until a successful refresh. |
| Unexpected database contents after restarting. | The server was launched from a different working directory and opened another database. | Stop the server and restart it in the intended working directory; inspect which SQLite file is being used. |
| SQLite write or server error. | The database path is not writable or another process is interfering. | Check directory permissions and server logs. Use only one AntriKampus server process for a given database. Preserve data before maintenance. |
| Take Ticket, Call Next, or Complete fails after it was sent. | The response may have been lost even if the server completed the operation. | Do not blindly retry. Refresh and verify the current server state first; seek staff assistance if the result is uncertain. |

For LAN diagnosis on Windows, replace the example IP with the actual server address:

```powershell
Test-NetConnection -ComputerName 192.168.1.10 -Port 5050
```

A successful TCP connection indicates port reachability only; it does not prove that all application requests work.

## 10. Data handling and limitations

- The SQLite database is stored on the server. Only authorized staff responses include student names.
- The staff PIN is checked server-side, but it is a shared PIN rather than an individual staff account.
- Requests and responses use plain TCP without TLS encryption. Student names and the staff PIN are therefore not protected against network interception. Use trusted local networks and fictional demonstration data; do not expose the server to the Internet or use this prototype as a production student-record system.
- Staff operations and the public display require manual action or refresh; there is no continuous synchronization or automatic daily queue reset.
- Previously retrieved student information can remain visible after an outage; treat it as stale until a new request succeeds. A failure message is not proof that a previously sent operation had no effect.
- Back up the server database responsibly when the server is stopped. Do not delete the database to reset a queue without explicit authorization and a backup.
- The current tests support selected normal workflows and fault scenarios. Broader LAN, manual usability, visual and protocol acceptance variations remain documented in the test plan.

## 11. Project documentation

| Document | Purpose |
| --- | --- |
| [docs/PRD.md](docs/PRD.md) | Product objectives, user roles, functional and non-functional requirements. |
| [docs/design.md](docs/design.md) | Architecture, OOP classes, interfaces, diagrams, data and GUI design. |
| [docs/protocol.md](docs/protocol.md) | TCP/JSON command contract, request and response fields, validation and error behavior. |
| [docs/test_plan.md](docs/test_plan.md) | Planned test cases, actual execution records, performance evidence and regression history. |
| Report.PDF | Final project report, evaluation and the actual contribution of each team member. |
| Declaration.PDF | Signed Academic Integrity Pledge required by the examination specification. |

This README serves as the user-level product documentation, including installation, operation, performance criteria, and troubleshooting. The technical documents provide the detailed specification and design baseline; the report and signed declaration are separate examination deliverables.
