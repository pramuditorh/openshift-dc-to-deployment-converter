import sys
from pathlib import Path

import yaml

from converter import convert_dc_to_deployment


BASE_DIR = Path(__file__).parent / "yaml-collections"


def process_cluster(cluster: str) -> None:
    """Process all DeploymentConfig files for a given cluster."""
    input_dir = BASE_DIR / cluster / "deploymentconfig"
    output_base = BASE_DIR / cluster / "deployment"

    if not input_dir.exists():
        print(f"Error: Input directory not found: {input_dir}")
        sys.exit(1)

    file_count = 0

    # Walk through namespace subdirectories
    for namespace_dir in sorted(input_dir.iterdir()):
        if not namespace_dir.is_dir():
            continue

        output_dir = output_base / namespace_dir.name
        output_dir.mkdir(parents=True, exist_ok=True)

        for dc_file in sorted(namespace_dir.glob("*.yaml")):
            with open(dc_file, "r") as f:
                dc = yaml.safe_load(f)

            if dc.get("kind") != "DeploymentConfig":
                print(f"  Skipping {dc_file.name} (not a DeploymentConfig)")
                continue

            deployment = convert_dc_to_deployment(dc)

            output_file = output_dir / dc_file.name
            with open(output_file, "w") as f:
                yaml.dump(deployment, f, default_flow_style=False, sort_keys=False)

            file_count += 1
            print(f"  Converted: {dc_file.relative_to(BASE_DIR)} -> {output_file.relative_to(BASE_DIR)}")

    print(f"\nDone. Converted {file_count} file(s) for cluster '{cluster}'.")


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python3 main.py <cluster>")
        print("Example: python3 main.py dev")
        sys.exit(1)

    cluster = sys.argv[1]
    print(f"Converting DeploymentConfig files for cluster: {cluster}\n")
    process_cluster(cluster)


if __name__ == "__main__":
    main()
