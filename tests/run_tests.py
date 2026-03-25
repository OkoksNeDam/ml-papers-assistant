import os
import json
import argparse
from datetime import datetime

from src.config.config_schema import config
from src.utils.setup_logging import setup_logging
from tests.category_tester import CategoryTester

logger = setup_logging(__name__)


def save_results(results: dict, output_dir: str = "test_results"):
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"test_results_{timestamp}.json")

    serializable = {
        "timestamp": timestamp,
        "total_tests": results["total_tests"],
        "categories": results["categories"],
        "category_counts": results["category_counts"],
        "category_results": results["category_results"],
        "confusion_matrix": results["confusion_matrix"],
        "most_confused": results["most_confused"]
    }

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(serializable, f, indent=2, ensure_ascii=False)

    logger.info(f"Results saved into {output_file}")
    return output_file


def run_tests():
    parser = argparse.ArgumentParser(description="Test search by categories")
    parser.add_argument(
        "--samples", "-n",
        type=int,
        default=5,
        help="Number of testing articles from each category"
    )
    parser.add_argument(
        "--k", "-k",
        type=int,
        nargs="+",
        default=[5, 10],
        help="K for metric precision@k"
    )
    parser.add_argument(
        "--output", "-o",
        default="test_results",
        help="Folder for output results"
    )
    parser.add_argument(
        "--save", "-s",
        action="store_true",
        help="Save results into JSON"
    )

    args = parser.parse_args()

    config.testing.samples_per_category = args.samples
    config.testing.k_values = args.k

    logger.info("Started search testing")
    logger.info(f"Number of test samples from each category: {args.samples}")
    logger.info(f"K for metric: {args.k}")
    logger.info(f"Folder with test data: {config.testing.test_data_dir}")

    tester = CategoryTester(test_data_dir=config.testing.test_data_dir)
    results = tester.run_test(
        samples_per_category=args.samples,
        k_values=args.k
    )

    tester.print_results(results)

    if args.save:
        output_file = save_results(results, args.output)
        logger.info(f"\nResults were saved into {output_file}")

    logger.info("Ended testing")


run_tests()
