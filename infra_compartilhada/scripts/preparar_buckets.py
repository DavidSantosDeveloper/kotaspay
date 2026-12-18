import os
import time

import boto3
from botocore.exceptions import (
    ClientError,
    ConnectionClosedError,
    EndpointConnectionError,
    ReadTimeoutError,
)


endpoint = os.environ["SEAWEEDFS_ENDPOINT_URL"]
s3 = boto3.client(
    "s3",
    endpoint_url=endpoint,
    aws_access_key_id=os.environ["SEAWEEDFS_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["SEAWEEDFS_SECRET_ACCESS_KEY"],
)

for bucket in (os.environ["BUCKET_INSTITUCIONAL"], os.environ["BUCKET_ASSOCIACOES"]):
    for tentativa in range(30):
        try:
            try:
                s3.head_bucket(Bucket=bucket)
            except ClientError as error:
                codigo = error.response.get("Error", {}).get("Code")
                if codigo not in {"404", "NoSuchBucket", "NotFound"}:
                    raise
                s3.create_bucket(Bucket=bucket)
                print(f"Bucket '{bucket}' criado em {endpoint}.")
            else:
                print(f"Bucket '{bucket}' já disponível em {endpoint}.")
            break
        except (ConnectionClosedError, EndpointConnectionError, ReadTimeoutError):
            if tentativa == 29:
                raise
            time.sleep(2)
