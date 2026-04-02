"""Shared conversion logic for OpenShift DeploymentConfig to Kubernetes Deployment."""

import copy


# OpenShift strategy type -> Kubernetes strategy type
STRATEGY_TYPE_MAP = {
    "Rolling": "RollingUpdate",
    "Recreate": "Recreate",
}


def convert_metadata(dc_metadata: dict) -> dict:
    """Convert DeploymentConfig metadata to Deployment metadata."""
    metadata = {}

    if "name" in dc_metadata:
        metadata["name"] = dc_metadata["name"]
    if "namespace" in dc_metadata:
        metadata["namespace"] = dc_metadata["namespace"]

    # Keep labels but remove OpenShift/velero-specific ones
    if "labels" in dc_metadata:
        labels = {
            k: v
            for k, v in dc_metadata["labels"].items()
            if not k.startswith("velero.io/")
        }
        if labels:
            metadata["labels"] = labels

    # Keep annotations but remove last-applied-configuration
    if "annotations" in dc_metadata:
        annotations = {
            k: v
            for k, v in dc_metadata["annotations"].items()
            if k != "kubectl.kubernetes.io/last-applied-configuration"
        }
        if annotations:
            metadata["annotations"] = annotations

    return metadata


def convert_strategy(dc_strategy: dict) -> dict:
    """Convert DeploymentConfig strategy to Deployment strategy."""
    strategy = {}

    dc_type = dc_strategy.get("type", "Rolling")
    strategy["type"] = STRATEGY_TYPE_MAP.get(dc_type, dc_type)

    if dc_type == "Rolling" and "rollingParams" in dc_strategy:
        rolling = {}
        params = dc_strategy["rollingParams"]
        if "maxSurge" in params:
            rolling["maxSurge"] = params["maxSurge"]
        if "maxUnavailable" in params:
            rolling["maxUnavailable"] = params["maxUnavailable"]
        if rolling:
            strategy["rollingUpdate"] = rolling

    return strategy


def convert_selector(dc_selector: dict) -> dict:
    """Convert flat selector to matchLabels format."""
    return {"matchLabels": copy.deepcopy(dc_selector)}


def convert_template(dc_template: dict) -> dict:
    """Convert pod template, removing OpenShift-specific fields."""
    template = copy.deepcopy(dc_template)

    # Remove creationTimestamp from template metadata
    if "metadata" in template:
        template["metadata"].pop("creationTimestamp", None)

    return template


def convert_dc_to_deployment(dc: dict) -> dict:
    """Convert a DeploymentConfig dict to a Deployment dict."""
    deployment = {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
    }

    # Metadata
    if "metadata" in dc:
        deployment["metadata"] = convert_metadata(dc["metadata"])

    # Spec
    dc_spec = dc.get("spec", {})
    spec = {}

    if "replicas" in dc_spec:
        spec["replicas"] = dc_spec["replicas"]
    if "revisionHistoryLimit" in dc_spec:
        spec["revisionHistoryLimit"] = dc_spec["revisionHistoryLimit"]

    # Selector (required in Deployment, must use matchLabels)
    if "selector" in dc_spec:
        spec["selector"] = convert_selector(dc_spec["selector"])

    # Strategy
    if "strategy" in dc_spec:
        spec["strategy"] = convert_strategy(dc_spec["strategy"])

    # Template
    if "template" in dc_spec:
        spec["template"] = convert_template(dc_spec["template"])

    deployment["spec"] = spec

    # Intentionally skip: triggers, test, status
    return deployment
