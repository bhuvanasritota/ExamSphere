from app.models.coding import TestCase
from app.models.enums import CodingSubmissionStatus
from app.schemas.coding import TestCaseResult
from app.services.code_execution_service import outputs_match, run_against_test_case


def evaluate_submission(
    language: str, source_code: str, test_cases: list[TestCase]
) -> tuple[CodingSubmissionStatus, float, float, list[TestCaseResult]]:
    """Runs `source_code` against every test case and returns:
    (overall_status, score_percentage, total_execution_time, per-test results).

    Hidden test cases never leak their input/expected/actual output in the
    returned results -- only whether they passed."""
    results: list[TestCaseResult] = []
    total_execution_time = 0.0
    any_timed_out = False
    any_errored = False
    passed_count = 0

    for tc in test_cases:
        execution = run_against_test_case(language, source_code, tc.input, tc.time_limit_seconds)
        total_execution_time += execution.execution_time

        passed = (
            not execution.timed_out
            and execution.exit_code == 0
            and outputs_match(execution.stdout, tc.expected_output)
        )
        if passed:
            passed_count += 1
        if execution.timed_out:
            any_timed_out = True
        elif execution.exit_code != 0:
            any_errored = True

        results.append(
            TestCaseResult(
                test_case_id=tc.id,
                is_hidden=tc.is_hidden,
                passed=passed,
                input=None if tc.is_hidden else tc.input,
                expected_output=None if tc.is_hidden else tc.expected_output,
                actual_output=None if tc.is_hidden else execution.stdout,
                execution_time=execution.execution_time,
                timed_out=execution.timed_out,
            )
        )

    total = len(test_cases)
    score_percentage = (passed_count / total * 100.0) if total else 0.0

    if any_timed_out:
        status = CodingSubmissionStatus.TIMEOUT
    elif any_errored and passed_count == 0:
        status = CodingSubmissionStatus.ERROR
    elif passed_count == total:
        status = CodingSubmissionStatus.PASSED
    else:
        status = CodingSubmissionStatus.FAILED

    return status, score_percentage, total_execution_time, results
