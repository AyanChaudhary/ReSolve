"""Emit CloudFormation JSON. Run once per isolated bucket in its owning account."""

import json
import sys


def template(purpose):
    if purpose not in {"artifact", "replica", "ledger", "ingest", "independent"}:
        raise ValueError("Unrecognized purpose")
    # Never expire accepted inputs or unresolved ledger entries on an age-only rule.
    rules = [
        {
            "Id": "abort-incomplete",
            "Status": "Enabled",
            "Prefix": "",
            "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 1},
        }
    ]
    if purpose == "independent":
        for prefix, days in [("daily/", 30), ("frequent/", 1)]:
            rules.append(
                {
                    "Id": prefix[:-1],
                    "Status": "Enabled",
                    "Prefix": prefix,
                    "ExpirationInDays": days,
                    "NoncurrentVersionExpiration": {"NoncurrentDays": 1},
                }
            )
    props = {
        "PublicAccessBlockConfiguration": {
            k: True
            for k in [
                "BlockPublicAcls",
                "IgnorePublicAcls",
                "BlockPublicPolicy",
                "RestrictPublicBuckets",
            ]
        },
        "OwnershipControls": {"Rules": [{"ObjectOwnership": "BucketOwnerEnforced"}]},
        "VersioningConfiguration": {"Status": "Enabled"},
        "BucketEncryption": {
            "ServerSideEncryptionConfiguration": [
                {
                    "ServerSideEncryptionByDefault": {
                        "SSEAlgorithm": "aws:kms",
                        "KMSMasterKeyID": {"Ref": "KeyArn"},
                    }
                }
            ]
        },
        "LifecycleConfiguration": {"Rules": rules},
        "Tags": [{"Key": "purpose", "Value": purpose}],
    }
    arn = {"Fn::GetAtt": ["Bucket", "Arn"]}
    objects = {"Fn::Sub": "${Bucket.Arn}/*"}
    deny = {
        "Effect": "Deny",
        "Principal": "*",
        "Action": "s3:*",
        "Resource": [arn, objects],
        "Condition": {"Bool": {"aws:SecureTransport": "false"}},
    }
    return {
        "AWSTemplateFormatVersion": "2010-09-09",
        "Parameters": {
            "KeyArn": {
                "Type": "String",
                "AllowedPattern": "arn:aws:kms:[a-z0-9-]+:[0-9]{12}:key/[a-zA-Z0-9-]+",
            }
        },
        "Resources": {
            "Bucket": {
                "Type": "AWS::S3::Bucket",
                "DeletionPolicy": "Retain",
                "UpdateReplacePolicy": "Retain",
                "Properties": props,
            },
            "Policy": {
                "Type": "AWS::S3::BucketPolicy",
                "Properties": {
                    "Bucket": {"Ref": "Bucket"},
                    "PolicyDocument": {"Version": "2012-10-17", "Statement": [deny]},
                },
            },
        },
        "Outputs": {"BucketName": {"Value": {"Ref": "Bucket"}}},
    }


if __name__ == "__main__":
    print(json.dumps(template(sys.argv[1]), indent=2))
