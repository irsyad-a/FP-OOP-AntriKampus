# AntriKampus — Test Plan and Execution Results

| Document information | Details |
| --- | --- |
| Product | AntriKampus |
| Course | EF234302 Object-Oriented Programming — Final Project |
| Version | 1.6 |
| Last updated | 18 December 2026 |
| Status | Both automated suites passed their respective reported executions; additional acceptance checks remain |

## 1. Purpose and scope

This document defines the test procedures and records the observed results for the desktop TCP client–server queue application. Its executable test matrix corresponds directly to the **28 existing unittest methods** and **13 supplementary real-server/GUI test methods** in the project. Each method is counted once, even when it covers multiple requirements.

The current report uses the actual executable methods as the unit of reporting. Version 1.5 contained an extended catalogue of 86 broader acceptance scenarios, many combining multiple variations or manual checks; it is retained as a historical extended verification plan. The 86-scenario catalogue is not the denominator for the executable suite results below. This reorganization does not change the PRD or protocol acceptance criteria, erase previous failures, or imply that untested variations have passed.

### 1.1 Test objectives

- Verify student ticket creation, status lookup, queue information, and estimated waiting time.
- Verify staff authorization, FIFO service, completion, and the single-active-ticket invariant.
- Verify read-only public queue information and omission of customer names.
- Verify the client/server communication contract, malformed requests and responses, and connection errors.
- Verify SQLite persistence and concurrent access.
- Verify real GUI workflows, outage feedback, and regression fixes.
- Evaluate response time and identify the remaining distributed and usability acceptance checks.

### 1.2 System under test

| Layer | Implementation |
| --- | --- |
| Presentation | Tkinter: QueueGUI, StudentView, StaffView, DisplayView |
| Network | QueueClient, QueueServer, newline-delimited UTF-8 JSON over TCP |
| Business logic | QueueManager, FIFO, ticket state transitions, locking |
| Data | Ticket model, QueueRepository interface, SQLiteQueueRepository |
| Test support | StubServer, socket mocks, raw TCP helper, temporary SQLite, unittest |

## 2. Testing strategy

| Test type | Approach and evidence |
| --- | --- |
| Unit | Exercise QueueManager name rules, queue ordering, status transitions, and estimated wait. |
| Database and persistence | Create and reopen temporary SQLite data; verify retained state and unique next number. |
| Stub/interface | Exercise the actual QueueClient against a TCP stub and controlled response/socket faults. |
| Protocol and integration | Exercise the real QueueServer with raw TCP, plus actual QueueClient-to-QueueServer integration with SQLite. |
| Multithreaded | Use a ten-worker pool for parallel ticket creation and Call Next attempts. |
| System and regression | Click the actual Tkinter controls using the supplementary test runner; inspect widget state and stored data. Modal dialogs are intercepted. |
| Performance | Time actual GET_QUEUE requests over loopback; report successful request latency and failures. |
| Distributed and usability | Separate-device LAN and visual/user evaluation are additional acceptance activities (Section 9). |

The interface-based strategy distinguishes the two sides of the contract: client-side tests validate the handling of stub responses and transport faults; server-side tests validate incoming raw messages, authorization, dispatch, queue operations, and responses. Real integration tests join both sides.

## 3. Test environment and execution

| Item | Reported or configured value |
| --- | --- |
| Operating system | Windows; AUT-02 and AUT-03 report Windows 11 (10.0.26300-SP0) |
| Python | 3.12.11 |
| GUI | Tkinter/Tcl-Tk on a graphical desktop |
| Network | 127.0.0.1 loopback; ephemeral test server ports |
| Database | Temporary SQLite fixtures; not the operational database |
| Credentials and names | Dedicated fictional test PINs and fictional names |
| Git HEAD | c29608eae23aae58f4f2cbd8199716700d09c61f |
| Revision caveat | AUT-01 HEAD was reported after execution; AUT-02/AUT-03 logged the same HEAD with modified tracked GUI and documentation files. A clean final-revision rerun has not been supplied. |

### 3.1 Run the existing automated suite

From the project root:

```powershell
python -m unittest discover -s tests -t . -p "test_*.py" -v
```

To retain the original Windows PowerShell output:

```powershell
python -m unittest discover -s tests -t . -p "test_*.py" -v 2>&1 | Tee-Object -FilePath test_results.txt
```

The PowerShell NativeCommandError heading seen in AUT-01 is associated with unittest progress written to stderr; the subsequent 28 successful methods and final OK are the observed test outcome.

### 3.2 Run the supplementary test suite

Place `test_gui_e2e.py` in the project root, beside `run_client.py`, and execute it on a graphical desktop:

```powershell
python -c "import gc, runpy; gc.disable(); runpy.run_path('test_gui_e2e.py', run_name='__main__')"
```

The temporary garbage-collection setting addresses a Tkinter object-teardown issue encountered during repeated automated window creation. It affects only this process. The runner starts real loopback servers on ephemeral ports, creates separate temporary databases, automatically responds to dialog boxes, and writes `gui_test_results.txt`. Do not start the production server for these tests. Preserve the initial and regression logs separately.

### 3.3 Test criteria

- **PASS:** all implemented assertions of the specified executable method completed successfully.
- **FAIL:** at least one assertion of the method failed.
- **ERROR:** the runner reported an unexpected exception.
- **SKIPPED:** the runner explicitly skipped the method.
- Additional manual or extended activities are identified separately; they are not counted as failures or successful automated methods.

A PASS applies to the listed concrete assertions, not to every possible variation of the associated requirement. Each test uses a fresh fixture unless persistence or recovery is intentionally being evaluated.

## 4. Existing automated test matrix — AUT-01

The following 28 rows map one-to-one to the actual test methods in the original suite. All were reported as successful on 18 December 2026. The procedure and expected result are summarized from the source assertions.

### 4.1 QueueClient with TCP stub — test_client.py

| ID | Test method | Procedure and expected result | AUT-01 |
| --- | --- | --- | --- |
| A-01 | test_ping | Send PING to StubServer; receive ok=true and PONG. | PASS |
| A-02 | test_empty_queue | Read fresh stub queue; current ticket is null, waiting count zero, list empty. | PASS |
| A-03 | test_take_ticket | Create two named tickets; receive Q0001 and Q0002, WAITING status and waiting count two. | PASS |
| A-04 | test_invalid_name | Submit empty, whitespace-only and 51-character names; receive VALIDATION_ERROR and no waiting tickets. | PASS |
| A-05 | test_student_privacy | Retrieve student and authorized staff snapshots; public ticket omits name, authorized staff receives expected name. | PASS |
| A-06 | test_invalid_staff_pin | Attempt staff read and call using invalid PIN; receive NOT_AUTHORIZED, with original queue unchanged. | PASS |
| A-07 | test_fifo_lifecycle | Create two tickets, call FIFO first, check second position/estimate, reject double call, complete first, call second. | PASS |
| A-08 | test_ticket_not_found | Look up nonexistent ticket; receive NOT_FOUND. | PASS |
| A-09 | test_unknown_command | Submit unsupported command; receive UNKNOWN_COMMAND. | PASS |

### 4.2 QueueClient protocol and connection errors — test_client.py

| ID | Test method | Procedure and expected result | AUT-01 |
| --- | --- | --- | --- |
| A-10 | test_fragmented_response | Controlled socket returns response in fragments; client reconstructs complete PONG response. | PASS |
| A-11 | test_invalid_json_response | Controlled socket returns invalid JSON; ClientProtocolError raised. | PASS |
| A-12 | test_missing_newline | Response ends without required LF; ClientProtocolError raised. | PASS |
| A-13 | test_invalid_ok_field | Response has invalid ok field; ClientProtocolError raised. | PASS |
| A-14 | test_oversized_request | Send request exceeding client byte limit; ClientProtocolError raised. | PASS |
| A-15 | test_connection_timeout | Simulate connection timeout; ClientConnectionError raised. | PASS |
| A-16 | test_connection_refused | Simulate refused connection; ClientConnectionError raised. | PASS |

These client-side tests verify the QueueClient's interface expectations. Stub results do not by themselves establish real production server conformance; real-server checks are listed separately below.

### 4.3 Concurrency — test_concurrency.py

| ID | Test method | Procedure and expected result | AUT-01 |
| --- | --- | --- | --- |
| A-17 | test_parallel_tickets_are_unique | Submit 30 creation requests through a ten-worker executor against the real server; 30 distinct returned ticket numbers. | PASS |
| A-18 | test_only_one_call_next_succeeds | Submit concurrent Call Next attempts through a ten-worker executor; exactly one successful response. | PASS |

The two tests demonstrate controlled multithreaded access. They do not assert a synchronized start barrier, maximum sustainable load, all persisted-row fields, or every concurrent completion/read combination.

### 4.4 QueueManager — test_manager.py

| ID | Test method | Procedure and expected result | AUT-01 |
| --- | --- | --- | --- |
| A-19 | test_name_rules | Reject whitespace-only and 51-character input; trim leading/trailing spaces from a valid name. | PASS |
| A-20 | test_fifo_and_single_serving | Create two tickets, call first, reject second call while active and invalid completion, complete active, then call second. | PASS |
| A-21 | test_position_and_estimate | Verify waiting position and five-minute estimated service model before and after call; active ticket has position and estimate zero. | PASS |
| A-22 | test_empty_and_missing | Empty queue call and missing ticket produce expected QUEUE_EMPTY and NOT_FOUND errors. | PASS |

### 4.5 Real server protocol — test_protocol.py

| ID | Test method | Procedure and expected result | AUT-01 |
| --- | --- | --- | --- |
| A-23 | test_bad_requests | Send invalid JSON, non-object JSON, unknown command, wrong name type and oversized request; receive exact expected error codes. | PASS |
| A-24 | test_client_drop_does_not_stop_server | Open and disconnect a socket; server logs warning and subsequent PING remains successful. | PASS |
| A-25 | test_full_flow | Use raw TCP to create ticket, call, complete and look up; confirm SERVING, DONE and null completed position. | PASS |
| A-26 | test_ping | Send PING over real TCP; exact response is ok=true and PONG. | PASS |
| A-27 | test_privacy_and_pin | Public response omits name; invalid staff PIN rejected; valid staff response contains expected name. | PASS |

### 4.6 Repository persistence — test_repository.py

| ID | Test method | Procedure and expected result | AUT-01 |
| --- | --- | --- | --- |
| A-28 | test_data_survives_restart | Reopen same SQLite database; original Q0001 stays SERVING and next ticket is Q0002. | PASS |

**AUT-01 result:** 28/28 passed, 0 failures, 0 errors, final unittest status OK, runtime 4.587 seconds. This is the team-provided original suite output, not a reported rerun after the later GUI corrections.

## 5. Supplementary real client/server and GUI test matrix

The 13 methods use the actual QueueClient, QueueServer, SQLite repository, and Tkinter controls rather than the stub. AUT-02 was the initial run; AUT-03 repeated the complete supplementary suite after the GUI corrections. Prior failed results are shown only where relevant, with the latest status alongside.

| ID | Test method | Procedure and expected result | AUT-02 initial | AUT-03 retest |
| --- | --- | --- | --- | --- |
| B-01 | test_loopback_latency_diagnostic | Run 20 actual sequential GET_QUEUE requests against a stable queue; correct current/waiting order; all respond within 1,000 ms on loopback. | PASS | PASS |
| B-02 | test_real_client_lifecycle | Actual client, real server, temporary SQLite: PING, two ticket creations, public/staff snapshot, FIFO call, status lookup, completion and persisted second-ticket state. | PASS | PASS |
| B-03 | test_real_client_server_down_and_recovery | Stop server, detect ClientConnectionError, reopen same test database on a new ephemeral port, retrieve existing WAITING ticket. | PASS | PASS |
| B-04 | test_G01_student_take_ticket | Click Ambil Nomor; verify generated ticket, prefilled lookup, WAITING feedback, session number and corresponding SQLite record. | PASS | PASS |
| B-05 | test_G02_invalid_student_names | Enter blank and whitespace-only names, click Ambil Nomor; warning, no waiting tickets and no new number displayed. | PASS | PASS |
| B-06 | test_G03_student_lookup_states | Check actual WAITING ticket position 2/estimate 10 minutes, SERVING position/estimate 0 and DONE dash values. | PASS | PASS |
| B-07 | test_G04_G12_staff_table_visible_and_rows | Refresh staff queue with correct PIN; verify two expected rows, waiting count, no active ticket, mapped table and nontrivial widget height. | FAIL | PASS |
| B-08 | test_G05_G12_wrong_pin_and_privacy | Change valid PIN to incorrect PIN; existing private rows clear, Refresh and Call Next rejected, ticket remains WAITING. | PASS | PASS |
| B-09 | test_G06_G07_real_gui_lifecycle | Create two tickets through GUI, call first, reject double-call, refresh/lookup, confirm completion, do not automatically promote second, explicitly call next. | PASS | PASS |
| B-10 | test_G09_G10_display_snapshot | Refresh public display for empty, idle, active and completed-only fixtures; verify current/count and selected FIFO list without tested names. | PASS | PASS |
| B-11 | test_G11_display_server_down | Populate display, stop actual server, refresh, verify no callback error and previous serving number cleared, restart on new endpoint and refresh successfully. | FAIL | PASS |
| B-12 | test_G13_student_server_down | Stop server after student refresh and lookup; verify error feedback and disconnected indicator; recover on new endpoint and correctly refresh changed queue. | PASS | PASS |
| B-13 | test_G14_navigation_and_session_memory | Recreate GUI pages; retained student ticket number and non-persistent staff PIN. | PASS | PASS |

**AUT-03 result:** 13/13 passed, 0 failures, 0 errors, 0 skipped; runtime 18.862 seconds. The precise implemented assertions are the acceptance boundary of this table. In particular, B-12 passed its error/recovery assertions, but both supplementary logs show that previously retrieved student queue and ticket data remain visible immediately after an outage. This is a remaining stale-data concern, not a claimed failure of the recorded test method.

## 6. Requirement traceability

Each requirement below maps to actual method IDs in Sections 4–5. Mapping means relevant behavior was exercised, not exhaustive acceptance of every requirement variation.

| PRD requirement / feature | Verification focus | Executable test evidence |
| --- | --- | --- |
| FR-01 / F01 | Obtain ticket and validate name | A-03, A-04, A-19, B-02, B-04, B-05 |
| FR-02 / F02, F08 | View and refresh queue | A-02, A-05, A-06, B-01, B-02, B-07, B-09, B-12 |
| FR-02 / F12 | Public queue display | A-05, A-27, B-10, B-11 |
| FR-03 / F03, F04, F05 | Ticket status, position, estimate | A-07, A-08, A-21, A-25, B-02, B-06, B-09 |
| FR-04 / F06 | Call next ticket, FIFO | A-07, A-18, A-20, A-25, B-02, B-09 |
| FR-05 / F07 | Complete current ticket | A-07, A-20, A-25, B-02, B-09 |
| FR-06 / F09 | Persist data | A-28, B-02, B-03 |
| FR-07 / F10 | Connection and exception handling | A-09–A-16, A-23, A-24, B-03, B-11, B-12 |
| F11 / NFR-02 | Concurrent access | A-17, A-18 |
| NFR-01 | Normal LAN latency target at most one second | B-01 loopback diagnostic; LAN measurement in Section 9 |
| NFR-03 | Server reliability / client disconnection | A-24, B-03, B-11, B-12 |
| NFR-04 | Persistence | A-28, B-03 |
| NFR-05 | Usable interface | B-04–B-13 selected automated GUI behavior; manual usability in Section 9 |
| NFR-06 | Server-side staff PIN validation | A-06, A-27, B-08 |
| NFR-07 | Public privacy | A-05, A-27, B-02, B-08, B-10 |
| NFR-08 | Maintainability and documented interfaces | Test separation across manager, repository, client, server and GUI; [design.md](design.md) and [protocol.md](protocol.md) |

All six protocol commands are exercised across A-23–A-27 and B-02; corresponding client/interface checks are present in A-01–A-16.

## 7. Execution summary and evaluation

### 7.1 Observed test runs

| Run ID | Date/time (WIB) | Scope | Passed | Failed | Errors / skipped | Runtime | Evidence |
| --- | --- | --- | ---: | ---: | --- | ---: | --- |
| AUT-01 | 18 Dec 2026; exact execution time unavailable | Original unittest suite | 28/28 | 0 | 0 / 0 | 4.587 s | Team-provided PowerShell output, test_results.txt |
| AUT-02 | 18 Dec 2026, 21:58:16 | Initial supplementary suite | 11/13 | 2 | 0 / 0 | 18.693 s | gui_test_results.txt |
| AUT-03 | 18 Dec 2026, 22:00:52 | Full supplementary regression | 13/13 | 0 | 0 / 0 | 18.862 s | gui_test_results(1).txt |

| Latest reported outcome per suite | Passed | Failed |
| --- | ---: | ---: |
| Original automated suite (AUT-01) | 28/28 | 0 |
| Supplementary suite (AUT-03) | 13/13 | 0 |
| **Total recorded successful methods across these two separate runs** | **41/41** | **0** |

The pass rate is 100% for each latest reported suite execution. The total is descriptive of the two reported runs, not a single 41-test run against a confirmed clean final commit, not a code-coverage percentage, and not proof that all acceptance variations have been executed. AUT-02 is retained as initial defect evidence; it is not counted a second time in the latest-outcome denominator.

### 7.2 Performance evaluation

The supplementary runner timed the actual QueueClient request/response operation for 20 sequential GET_QUEUE requests against a real server on loopback.

| Run | Successful / sent | Minimum (ms) | Average (ms) | Maximum (ms) | Requests above 1,000 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| AUT-02 | 20/20 | 13.465 | 16.134 | 24.889 | 0 |
| AUT-03 | 20/20 | 1.174 | 11.649 | 22.420 | 0 |

The latest diagnostic returned all 20 responses within 1,000 ms; the measurements include client serialization, TCP connection and transfer, server processing and response parsing. They exclude manual typing, GUI rendering and time waiting for campus service. This is a loopback result; the normal LAN response target in the PRD requires separate-device measurement. The timing difference between runs is not evidence that the GUI fixes caused a speed increase.

### 7.3 Performance and quality criteria

| Criterion | Target / evaluation method | Observed evidence |
| --- | --- | --- |
| Normal LAN request latency | At most 1,000 ms per normal request | Loopback target satisfied in B-01; LAN measurement outstanding. |
| Concurrent ticket access | At least 10 workers, no duplicate returned ticket number | A-17: 30 distinct numbers from 30 requests through ten-worker executor. |
| Single-active-ticket behavior | Only one concurrent Call Next succeeds | A-18: exactly one successful response. |
| FIFO and completion | Correct selected order and state transitions | A-07, A-20, A-25, B-02, B-09 passed. |
| Persistence | Retain needed state after reopening same database | A-28 and B-03 passed selected checks. |
| Public privacy and staff access | No tested student name leak; wrong PIN denied | A-05, A-06, A-27, B-08 and B-10 passed. |
| Client/server failures | Detect communication failure, avoid stopping server, recover tested workflow | A-15, A-16, A-24, B-03, B-11, B-12 passed in reported runs. |
| User task completion | Users can perform essential student, staff, and display tasks | Automated GUI workflow passed; direct participant and layout evaluation remain additional criteria. |

## 8. Defects and regression evaluation

| ID | Initial observation | Corrective action recommended to team | Latest targeted regression |
| --- | --- | --- | --- |
| DEF-01 / legacy G-04, G-12 | AUT-02: staff waiting Treeview contained correct data but was not mapped. The reviewed parent frame lacked geometry management. | Attach table_frame to its parent using pack(fill="both", expand=True). | B-07 passed in AUT-03; mapped widget and correct rows verified. **Resolved in tested scenario.** |
| DEF-02 / legacy G-11, N-02 | AUT-02: display refresh during server outage raised AttributeError due to missing clear_display method. | Add clear_display to reset current and count, empty the list and present failure information. | B-11 passed in AUT-03; outage and recovery assertions verified. **Resolved in tested scenario.** |
| OBS-03 / legacy G-13 | Both supplementary logs retain previous student queue and ticket text after an outage, despite showing an error and later recovering. | Mark old values as stale or unavailable until successful refresh; evaluate malformed-response paths. | B-12 passed implemented error/recovery assertions. Explicit stale labeling remains an additional improvement. |

The initial failures and the successful retest are preserved for regression traceability. The proposed changes were communicated to the team and the subsequent run passed; the exact final source diff was not supplied. No unresolved automated assertion failure was reported by AUT-03.

## 9. Remaining acceptance activities

The following activities extend the 41 executable methods. They are grouped here rather than repeated as dozens of incomplete variants in the main execution matrix. They still matter for the stated exam specification, especially distributed testing. Do not represent these activities as completed without actual evidence.

| ID | Additional activity | Procedure and success criterion | Evidence status |
| --- | --- | --- | --- |
| M-01 | Distributed LAN workflow and latency | Use separate computers on the same trusted LAN. Launch the real server, connect a client using the server's private IP, exercise take/call/lookup/complete/display refresh, and verify state and privacy. Measure 20 real GET_QUEUE responses; normal LAN response target is at most 1,000 ms. | Separate-device evidence pending; loopback is not LAN. |
| M-02 | Manual visual/usability check | Inspect all three dashboards at normal and minimum window sizes. If possible, observe voluntary participants performing core tasks without help; record task completion, durations, errors, and feedback. Use fictional names. | Automated GUI assertions available; independent observations pending. |
| M-03 | Extended fault and interface variations | Check malformed server payloads within each GUI view, staff outage, explicit stale markers, response loss after mutations, exact protocol field/byte-boundary variations, and recovery via the same endpoint. Use controlled fixtures/stubs. | Selected fault paths covered; extended variations are not fully evidenced. |
| M-04 | Extended concurrency, storage and performance | Check concurrent completions, synchronized read/write bursts, persisted-row reconciliation, full restart field equality, database constraints, throughput and resource handling. | Core concurrency/persistence checks passed; extended measurements and assertions remain future work. |
| M-05 | Final revision confirmation | After saving and committing the final implementation, record git status and git rev-parse HEAD; rerun both suites on that revision and retain output. | Latest two reported suites passed separately; a clean final-revision rerun has not been supplied. |

### 9.1 Distributed test preparation (M-01)

1. On the server computer, start `run_server.py` with a dedicated fictional test PIN and identify its actual private LAN IP.
2. On another computer, launch `python run_client.py --host SERVER_IP --port 5050`, replacing SERVER_IP with that IP.
3. Obtain two fictional tickets in the student view; use a staff client to call the first, check student and public display state after Refresh, complete it, and verify that the next ticket remains waiting until explicitly called.
4. Confirm public views contain numbers only, and staff reads require the correct PIN.
5. Measure 20 complete GET_QUEUE operations using actual QueueClient with a monotonic timer. Record server/client devices, network connection, date, successful/failed requests and minimum/mean/maximum latency. Report the network as LAN only if separate devices were actually used.

## 10. Conclusion and evidence handling

The original 28-method suite and the supplementary 13-method suite passed their latest reported executions. The supplementary test process reproduced two GUI defects, and the same targeted tests passed after correction. The evidence supports the principal queue workflows, server/client communication, selected failure handling, database persistence and controlled concurrent access. The latest loopback benchmark also met the diagnostic response-time threshold.

The reported successes do not establish production readiness or exhaustive acceptance of all PRD requirements. The remaining distributed, usability, extended fault and load evaluations must be reported as pending unless executed and evidenced by the team.

Retain the original and regression logs, final source revision, test scripts, and any real screenshots or additional measurements. When reporting results, refer to the exact run and its environment. Do not use real customer names, production credentials, or private databases in publicly submitted evidence.

**End of Document — AntriKampus Test Plan and Execution Results v1.6**
