# Database

PostgreSQL in production/Docker; SQLite is used as a substitute for fast
local unit tests only (see `docs/TROUBLESHOOTING.md` for why). All 15 tables
below are defined as SQLAlchemy 2.x models under `backend/app/models/` and
versioned via a single Alembic migration at
`backend/alembic/versions/eb41db913a75_initial_schema.py`.

Every table uses a UUID primary key (`UUIDPrimaryKeyMixin`). `Exam` and
`User` additionally get `created_at`/`updated_at` via `TimestampMixin`.

## Entities

### `users`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| email | string(255) | unique, indexed |
| password_hash | string(255) | bcrypt via passlib |
| full_name | string(255) | |
| role | enum: STUDENT / EXAMINER / ADMIN | |
| is_active | bool | default true |
| created_at, updated_at | timestamptz | |

### `exams`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| title, description, instructions | string/text | |
| duration_minutes | int | |
| start_time, end_time | timestamptz | exam attempt window |
| total_marks | int | sum of `exam_questions.marks`, maintained by the API |
| passing_marks | int | |
| status | enum: DRAFT / PUBLISHED / ACTIVE / COMPLETED / ARCHIVED | only DRAFT is currently editable |
| randomize_questions, randomize_options | bool | |
| webcam_required, fullscreen_required, tab_detection_enabled | bool | proctoring config |
| created_by | UUID -> users.id | |

### `exam_questions` (association table)
| column | type | notes |
|---|---|---|
| exam_id | UUID -> exams.id | composite PK (with question_id) |
| question_id | UUID -> questions.id | composite PK |
| order | int | display order within the exam |
| marks | int | per-exam marks (may differ from the question's own default) |

### `questions`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| type | enum: MCQ / CODING / SUBJECTIVE | |
| title, description | string(500)/text | |
| marks | int | default marks (can be overridden per-exam) |
| difficulty | enum: EASY / MEDIUM / HARD | |
| subject, topic | string(120) | both indexed, used for filtering and auto-generation |
| explanation | text, nullable | |
| created_by | UUID -> users.id | |
| created_at | timestamptz | |

### `mcq_options`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| question_id | UUID -> questions.id | cascade delete |
| option_text | text | |
| is_correct | bool | **never** sent to students taking an exam |

### `exam_sessions`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| exam_id | UUID -> exams.id | indexed |
| student_id | UUID -> users.id | indexed |
| started_at, expires_at, submitted_at | timestamptz, nullable | `expires_at` is server-computed, see ARCHITECTURE.md |
| status | enum: NOT_STARTED / IN_PROGRESS / SUBMITTED / AUTO_SUBMITTED / TERMINATED | indexed |
| risk_score | float | additive, capped at 100, see the proctoring service |

### `answers`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID -> exam_sessions.id | cascade delete, indexed |
| question_id | UUID -> questions.id | |
| answer_text | text, nullable | free text / code |
| selected_option | UUID -> mcq_options.id, nullable | |
| saved_at, submitted_at | timestamptz | |

### `answer_versions`
Append-only autosave history for an `Answer`. Same shape as `answers` minus
the FK to session/question (linked via `answer_id`), plus `saved_at`. Never
updated or deleted -- every autosave call appends a new row here.

### `coding_submissions`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID -> exam_sessions.id | cascade delete, indexed |
| question_id | UUID -> questions.id | |
| language | string(50) | only `python`/`python3` currently execute -- see SECURITY.md |
| source_code | text | |
| submitted_at | timestamptz | |
| status | enum: QUEUED / RUNNING / PASSED / FAILED / ERROR / TIMEOUT | indexed |
| score | float | percentage of test cases passed (0-100) |
| execution_time | float, nullable | seconds, summed across all test cases |
| memory_usage | int, nullable | KB -- **column exists but is not yet populated** (the sandbox enforces a memory *limit* but doesn't currently report peak usage back) |

### `test_cases`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| question_id | UUID -> questions.id | cascade delete, indexed |
| input | text | stdin fed to the submission |
| expected_output | text | whitespace-tolerant comparison, see SECURITY.md |
| is_hidden | bool | hidden test cases never expose input/expected/actual output to students |
| time_limit_seconds | float | default 2.0, max 10.0 (enforced at the schema level) |

### `subjective_evaluations`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| answer_id | UUID -> answers.id | cascade delete, indexed |
| suggested_score, final_score | float, nullable | **table exists; no workflow populates it yet** (planned: subjective evaluation phase) |
| evaluator_id | UUID -> users.id, nullable | |
| feedback | text, nullable | |
| evaluated_at | timestamptz, nullable | |

### `proctoring_events`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID -> exam_sessions.id | cascade delete, indexed |
| event_type | enum: TAB_SWITCH / FULLSCREEN_EXIT / NO_FACE / MULTIPLE_FACES / CAMERA_DISABLED / CAMERA_DISCONNECTED / WINDOW_BLUR / WINDOW_FOCUS | indexed. Only TAB_SWITCH/FULLSCREEN_EXIT/WINDOW_BLUR/WINDOW_FOCUS are currently emitted by the frontend -- the camera-related types exist but nothing populates them yet (no webcam ML integration) |
| timestamp | timestamptz | server clock, not client-reported |
| event_metadata | portable JSON, nullable | JSONB on Postgres, JSON on SQLite |
| severity | enum: LOW / MEDIUM / HIGH | computed server-side, see the proctoring service |

### `plagiarism_reports`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| submission_id | UUID -> coding_submissions.id | unique |
| similarity_percentage | float | |
| matched_submission_id | UUID -> coding_submissions.id, nullable | |
| matched_content_metadata | portable JSON, nullable | |
| risk_level | enum: LOW / MEDIUM / HIGH | |
| created_at | timestamptz | |

**Table exists; no similarity-detection logic has been implemented yet.**

### `results`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID -> exam_sessions.id | unique |
| total_marks | int | |
| obtained_marks | float | |
| percentage | float | |
| grade | string(5), nullable | |
| pass_status | enum: PASS / FAIL | |
| rank | int, nullable | |
| generated_at | timestamptz | |

**Table exists; no result-generation/aggregation logic has been implemented
yet** -- MCQ answers are stored but never auto-graded against `is_correct`,
and coding submission scores are never rolled up into a session-level result.

### `audit_logs`
| column | type | notes |
|---|---|---|
| id | UUID | PK |
| user_id | UUID -> users.id, nullable | |
| action | string(120) | indexed |
| resource, resource_id | string(120) | |
| timestamp | timestamptz | |
| ip_address | string(64), nullable | |
| extra_metadata | portable JSON, nullable | |

**Table exists; nothing writes to it yet** -- no endpoint currently creates
audit log entries.

## Migrations

```bash
cd backend
alembic revision --autogenerate -m "description of the change"
alembic upgrade head
```

The single existing migration was generated against SQLite in this
environment (see TROUBLESHOOTING.md) and has been verified to `upgrade` and
`downgrade` cleanly. It has not yet been run against a live PostgreSQL
instance -- do this before relying on it in a real deployment.
