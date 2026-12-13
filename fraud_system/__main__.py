import argparse
import json
import logging
import os
import sys
from getpass import getpass

from .config import ARTIFACTS, MODEL_VERSION


def main():
    parser = argparse.ArgumentParser(prog="python -m fraud_system")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate-data")
    prepare = sub.add_parser("prepare")
    prepare.add_argument("--split", choices=("train","test"), default="train")
    training = sub.add_parser("train")
    training.add_argument("--version",default="v001")
    training.add_argument("--smoke-rows",type=int)
    training.add_argument("--enhanced", action="store_true",
                          help="Use transaction context features and the precision-tuned training profile")
    training.add_argument("--stratified-seed", type=int,
                          help="Use full stratified 80/20 training with this split seed")
    evaluation = sub.add_parser("evaluate")
    evaluation.add_argument("--version",default=MODEL_VERSION)
    evaluation.add_argument("--baseline", help="Compare the candidate against a full bundle on the same labelled holdout")
    precision = sub.add_parser("precision-study", help="Evaluate a joint precision and recall target on chronological splits")
    research_profile = precision.add_mutually_exclusive_group()
    research_profile.add_argument("--larger-fit", action="store_true", help="Fit the 80% target study on the earliest 75%")
    research_profile.add_argument("--tuned", action="store_true", help="Tune a larger-fit ensemble for a joint 60% target")
    research_profile.add_argument("--verify-tuned", action="store_true", help="Re-score the holdout using the saved tuned ensemble")
    research_profile.add_argument("--individual", action="store_true", help="Tune individual classifiers and the anomaly detector")
    research_profile.add_argument("--verify-individual", action="store_true", help="Re-score the holdout using the saved individual models")
    worker = sub.add_parser("worker")
    worker.add_argument("--version",default=MODEL_VERSION)
    worker.add_argument("--once",action="store_true")
    sub.add_parser("seed-users")
    sub.add_parser("openapi")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s %(message)s")
    if args.command == "validate-data":
        from .data import validate_data,write_json
        result = validate_data()
        write_json(ARTIFACTS/"data-validation.json",result)
        print(json.dumps({"labels":result["labels"],"joins":result["joins"]},indent=2))
    elif args.command == "prepare":
        import pyarrow as pa
        import pyarrow.parquet as pq
        from .data import KEY,TARGET,TIME,eligible,features,iter_joined
        output = ARTIFACTS/"prepared"/f"{args.split}.parquet"
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_suffix(".tmp")
        writer = None
        count = 0
        try:
            for frame in iter_joined(args.split, labels=args.split=="train"):
                frame = frame[eligible(frame)]
                prepared = features(frame)
                for name in (KEY,TIME,TARGET):
                    if name in frame:
                        prepared[name] = frame[name]
                table = pa.Table.from_pandas(prepared,preserve_index=False)
                if writer is None:
                    writer = pq.ParquetWriter(temporary,table.schema,compression="zstd")
                writer.write_table(table)
                count += len(frame)
            if writer is None:
                raise ValueError("No eligible rows")
            writer.close()
            writer = None
            temporary.replace(output)
        finally:
            if writer:
                writer.close()
            temporary.unlink(missing_ok=True)
        print(f"{count:,} prepared rows in {output}")
    elif args.command == "train":
        from .learning import train
        if args.smoke_rows is not None and args.smoke_rows < 1000:
            parser.error("--smoke-rows must be at least 1000")
        if args.stratified_seed is not None and (args.smoke_rows is not None or args.stratified_seed < 0):
            parser.error("--stratified-seed requires a nonnegative seed and the full training archive")
        result = train(args.version, limit=args.smoke_rows, enhanced=args.enhanced, split_seed=args.stratified_seed)
        print(f"Saved {result['profile']} bundle {result['version']}")
    elif args.command == "evaluate":
        from .evaluation import evaluate
        result = evaluate(args.version, baseline_version=args.baseline)
        print(json.dumps({"bundle":result["bundle"],"rows":result["rows"],
                          "average_precision":result["models"]["ensemble"]["average_precision"]},indent=2))
    elif args.command == "precision-study":
        if args.individual or args.verify_individual:
            from .individual_study import individual_study, verify_individual_study

            result = verify_individual_study() if args.verify_individual else individual_study()
            print(json.dumps(result, indent=2))
        else:
            from .precision_study import precision_study, verify_tuned_ensemble

            if args.verify_tuned:
                print(json.dumps(verify_tuned_ensemble(), indent=2))
            else:
                precision_study(larger_fit=args.larger_fit, tuned=args.tuned)
    elif args.command == "worker":
        from .worker import Worker
        process = Worker(args.version)
        if args.once:
            process.run_one()
        else:
            process.serve()
    elif args.command == "seed-users":
        secret = os.environ.get("FRAUD_DEMO_PASSWORD")
        if not secret and sys.stdin.isatty():
            secret = getpass("Local demo password (at least 12 characters): ")
        if not secret:
            parser.error("Set FRAUD_DEMO_PASSWORD before creating prototype users")
        if len(secret) < 12:
            parser.error("Demo password must contain at least 12 characters")
        from .api import seed_users
        seed_users(secret)
    elif args.command == "openapi":
        from .api import app
        from .data import write_json
        write_json(ARTIFACTS/"openapi.json",app.openapi())


if __name__ == "__main__":
    main()
