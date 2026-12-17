
import argparse
import json
import sys
import time
import uuid

from agent.workflow import build_workflow

from agent.tracing import (
    RunTracer,
    set_tracer,
    reset_tracer,
    trace_event,
)


DEFAULT_QUERY = (
    "Investigate the recent decline in store revenue, "
    "identify the root causes and urgent inventory risks, "
    "and propose safe corrective actions."
)


def main() -> int:
    """Run the Store Operations AI Agent."""

    parser = argparse.ArgumentParser(
        description="Store Operations AI Agent"
    )

    parser.add_argument(
        "--query",
        type=str,
        default=DEFAULT_QUERY,
        help="Business question for the AI agent.",
    )

    args = parser.parse_args()

    run_id = str(uuid.uuid4())

    print("=" * 65)
    print("STORE OPERATIONS AI AGENT")
    print("=" * 65)

    print(f"Run ID: {run_id}")
    print(f"Query: {args.query}")

    print(
        "Mode: Diagnosis, approval, "
        "execution and verification"
    )

    print("=" * 65)

    start_time = time.perf_counter()

    tracer = RunTracer(
        run_id=run_id,
        user_query=args.query,
    )

    tracer_token = set_tracer(tracer)

    final_report = None
    run_status = "failed"
    error_message = None
    exit_code = 1

    try:

        trace_event(
            "run_started",
            run_id=run_id,
            user_query=args.query,
        )

        graph = build_workflow()

        initial_state = {
            "run_id": run_id,
            "user_query": args.query,
            "trace_events": [],
            "errors": [],
        }

        result = graph.invoke(initial_state)

        final_report = json.loads(
            result["final_report"]
        )

        run_status = final_report[
            "execution_status"
        ]

        tracer.set_token_usage(
            result.get("token_usage", {})
        )

        elapsed_time = round(
            time.perf_counter() - start_time,
            3,
        )

        print("\n" + "=" * 65)
        print("FINAL AGENT REPORT")
        print("=" * 65)

        print(
            json.dumps(
                final_report,
                indent=2,
            )
        )

        print("\n" + "=" * 65)
        print(f"Run ID: {run_id}")
        print(f"Execution time: {elapsed_time} seconds")
        print(f"Execution status: {run_status}")

        if run_status == "success":

            print(
                "Agent execution completed successfully."
            )

            exit_code = 0

        elif run_status == "no_approved_actions":

            print(
                "Agent completed without modifying "
                "the store."
            )

            exit_code = 0

        elif run_status == "partial_success":

            print(
                "Agent completed with partially "
                "successful actions."
            )

            exit_code = 1

        else:

            print(
                "Agent completed with execution failures. "
                "Review the verification results."
            )

            exit_code = 1

        print("=" * 65)

        trace_event(
            "run_completed",
            status=run_status,
            exit_code=exit_code,
            latency_seconds=elapsed_time,
        )

    except KeyboardInterrupt:

        run_status = "cancelled"

        error_message = "Execution cancelled by user."

        exit_code = 130

        print("\nAgent execution cancelled.")

        trace_event(
            "run_cancelled",
            reason=error_message,
        )

    except Exception as error:

        run_status = "failed"

        error_message = (
            f"{type(error).__name__}: {error}"
        )

        exit_code = 1

        print(
            f"\n[ERROR] {error_message}",
            file=sys.stderr,
        )

        trace_event(
            "run_error",
            error_type=type(error).__name__,
            error=str(error),
        )

    finally:

        try:

            tracer.save(
                status=run_status,
                final_report=final_report,
                error=error_message,
            )

        except Exception as trace_error:

            print(
                f"[TRACE ERROR] {trace_error}",
                file=sys.stderr,
            )

            if exit_code == 0:
                exit_code = 1

        finally:

            reset_tracer(tracer_token)

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
