"""
Create an S3 bucket and a dedicated, bucket-scoped IAM user whose keys can be
shared with another person/team so they can store data in that bucket.

Your own credentials (access key, secret, session token) are read from the
environment and are NEVER written to the output file. The other party only
gets keys for a new IAM user that can access this one bucket and nothing else.

Usage:
    export AWS_ACCESS_KEY_ID=...
    export AWS_SECRET_ACCESS_KEY=...
    export AWS_SESSION_TOKEN=...        # only if you have temporary credentials
    export AWS_REGION=us-east-1

    python main.py --bucket my-unique-bucket-name
"""

import argparse
import json
import os
import sys

import boto3
from botocore.exceptions import ClientError


def get_session(region: str) -> boto3.Session:
    access_key = os.environ.get("AWS_ACCESS_KEY_ID")
    secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY")
    session_token = os.environ.get("AWS_SESSION_TOKEN")  # optional

    if not access_key or not secret_key:
        sys.exit("Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY (and AWS_SESSION_TOKEN if temporary).")

    return boto3.Session(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        aws_session_token=session_token,
        region_name=region,
    )


def create_bucket(s3, bucket: str, region: str) -> None:
    try:
        if region == "us-east-1":
            s3.create_bucket(Bucket=bucket)
        else:
            s3.create_bucket(
                Bucket=bucket,
                CreateBucketConfiguration={"LocationConstraint": region},
            )
        print(f"Created bucket: {bucket}")
    except ClientError as e:
        if e.response["Error"]["Code"] == "BucketAlreadyOwnedByYou":
            print(f"Bucket already exists and is yours: {bucket}")
        else:
            raise

    # Keep the bucket private and encrypted at rest.
    s3.put_public_access_block(
        Bucket=bucket,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True,
        },
    )
    s3.put_bucket_encryption(
        Bucket=bucket,
        ServerSideEncryptionConfiguration={
            "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]
        },
    )


def create_bucket_user(iam, bucket: str, user_name: str, read_only: bool) -> dict:
    try:
        iam.create_user(UserName=user_name)
        print(f"Created IAM user: {user_name}")
    except ClientError as e:
        if e.response["Error"]["Code"] != "EntityAlreadyExists":
            raise
        print(f"IAM user already exists: {user_name}")

    object_actions = ["s3:GetObject"]
    if not read_only:
        object_actions += ["s3:PutObject", "s3:DeleteObject", "s3:AbortMultipartUpload"]

    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": ["s3:ListBucket", "s3:GetBucketLocation"],
                "Resource": f"arn:aws:s3:::{bucket}",
            },
            {
                "Effect": "Allow",
                "Action": object_actions,
                "Resource": f"arn:aws:s3:::{bucket}/*",
            },
        ],
    }
    iam.put_user_policy(
        UserName=user_name,
        PolicyName=f"{bucket}-access",
        PolicyDocument=json.dumps(policy),
    )

    key = iam.create_access_key(UserName=user_name)["AccessKey"]
    return {"access_key_id": key["AccessKeyId"], "secret_access_key": key["SecretAccessKey"]}


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an S3 bucket and shareable bucket-only credentials.")
    parser.add_argument("--bucket", required=True, help="Globally unique bucket name (lowercase, 3-63 chars)")
    parser.add_argument("--region", default=os.environ.get("AWS_REGION", "us-east-1"))
    parser.add_argument("--user-name", help="IAM user to create for the other party (default: <bucket>-writer)")
    parser.add_argument("--read-only", action="store_true", help="Share read-only access instead of read/write")
    parser.add_argument("--output", default="share_details.json", help="File to write the shareable details to")
    args = parser.parse_args()

    session = get_session(args.region)
    s3 = session.client("s3")
    iam = session.client("iam")

    create_bucket(s3, args.bucket, args.region)
    creds = create_bucket_user(iam, args.bucket, args.user_name or f"{args.bucket}-writer", args.read_only)

    details = {
        "bucket": args.bucket,
        "region": args.region,
        "access_key_id": creds["access_key_id"],
        "secret_access_key": creds["secret_access_key"],
        "permissions": "read-only" if args.read_only else "read/write",
        "example_upload": f"aws s3 cp ./file.csv s3://{args.bucket}/file.csv --region {args.region}",
    }

    # Owner-only file permissions: it contains a secret.
    fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(details, f, indent=2)

    print(f"\nShareable details written to {args.output}")
    print("Send this through a secure channel (password manager / secrets vault), not plain email or chat.")


if __name__ == "__main__":
    main()
