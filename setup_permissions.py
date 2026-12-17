"""Attach narrowly scoped KB, Memory, and Browser permissions to a deployed AgentCore role.

Run after `agentcore deploy`. Set KB_ID, MEMORY_ID and optionally AWS_REGION
in your shell or deployment environment. This script never imports main.py.

Preview: uv run setup_permissions.py
Apply:   uv run setup_permissions.py --apply
"""

import argparse
import json
import os
from pathlib import Path
import re
import sys

import boto3
from botocore.exceptions import BotoCoreError, ClientError
import yaml

POLICY_NAME = "CustomerSupportIntegrations"


def deployment(config, agent_name, region):
    if not isinstance(config, dict):
        raise ValueError("Deployment configuration must be a YAML mapping")
    name = agent_name or config.get("default_agent")
    agent = (config.get("agents") or {}).get(name)
    if not isinstance(agent, dict):
        raise ValueError("Agent not found; run agentcore configure/deploy or pass --agent")
    aws = agent.get("aws") or {}
    role_arn = aws.get("execution_role") or ""
    match = re.fullmatch(r"arn:([a-z0-9-]+):iam::(\d{12}):role/(.+)", role_arn)
    runtime_id = (agent.get("bedrock_agentcore") or {}).get("agent_id")
    if not match or not runtime_id:
        raise ValueError("Deployed runtime ID and execution role are required")
    partition, account, role_path = match.groups()
    if aws.get("region") != region or str(aws.get("account")) != account:
        raise ValueError("Deployment region/account mismatch")
    return name, partition, account, role_arn, role_path.rsplit("/", 1)[-1], runtime_id


def build_policy(partition, account, region, kb_id, memory_id):
    memory_arn = f"arn:{partition}:bedrock-agentcore:{region}:{account}:memory/{memory_id}"
    return {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": "bedrock:Retrieve",
         "Resource": f"arn:{partition}:bedrock:{region}:{account}:knowledge-base/{kb_id}"},
        {"Effect": "Allow", "Action": [
            "bedrock-agentcore:GetMemory",
            "bedrock-agentcore:RetrieveMemoryRecords",
            "bedrock-agentcore:CreateEvent",
        ], "Resource": [memory_arn, memory_arn + "/*"]},
        {"Effect": "Allow", "Action": [
            "bedrock-agentcore:StartBrowserSession",
            "bedrock-agentcore:StopBrowserSession",
            "bedrock-agentcore:GetBrowserSession",
            "bedrock-agentcore:UpdateBrowserStream",
            "bedrock-agentcore:ConnectBrowserAutomationStream",
        ], "Resource": f"arn:{partition}:bedrock-agentcore:{region}:aws:browser/aws.browser.v1"},
    ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parent / ".bedrock_agentcore.yaml")
    parser.add_argument("--agent", help="Configured agent name (defaults to default_agent)")
    parser.add_argument("--profile", help="AWS profile, if needed")
    parser.add_argument("--apply", action="store_true", help="Actually update the IAM role (default is preview)")
    args = parser.parse_args()
    try:
        region = os.getenv("AWS_REGION", "us-east-1").strip()
        kb_id = os.getenv("KB_ID", "").strip()
        memory_id = os.getenv("MEMORY_ID", "").strip()
        if not re.fullmatch(r"[A-Za-z0-9]{10}", kb_id):
            raise ValueError("Set KB_ID to your 10-character Knowledge Base ID")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,99}-[A-Za-z0-9]{10}", memory_id):
            raise ValueError("Set MEMORY_ID to your AgentCore Memory ID")
        config = yaml.safe_load(args.config.read_text(encoding="utf-8"))
        name, partition, account, role_arn, role_name, runtime_id = deployment(config, args.agent, region)
        policy = build_policy(partition, account, region, kb_id, memory_id)
        print(f"Agent: {name}\nRole: {role_arn}\nPolicy: {POLICY_NAME}")
        if not args.apply:
            print(json.dumps(policy, indent=2))
            print("Preview only. Use --apply to make changes.")
            return 0
        session = boto3.Session(profile_name=args.profile, region_name=region)
        if session.client("sts").get_caller_identity()["Account"] != account:
            raise ValueError("AWS credentials do not match deployment account")
        control = session.client("bedrock-agentcore-control")
        runtime = control.get_agent_runtime(agentRuntimeId=runtime_id)
        if runtime.get("roleArn") != role_arn:
            raise ValueError("Runtime execution role differs from deployment configuration")
        session.client("bedrock-agent").get_knowledge_base(knowledgeBaseId=kb_id)
        control.get_memory(memoryId=memory_id)
        session.client("iam").put_role_policy(
            RoleName=role_name, PolicyName=POLICY_NAME, PolicyDocument=json.dumps(policy)
        )
        print("Permissions applied. Allow time for IAM propagation.")
        return 0
    except (OSError, ValueError, yaml.YAMLError, BotoCoreError, ClientError) as exc:
        print(f"Setup failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
