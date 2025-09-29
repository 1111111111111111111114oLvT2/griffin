# If you need more information about configurations,
# visit the AWS docs:
# https://aws.amazon.com/developer/language/python/
from typing import Any
import boto3
from botocore.exceptions import ClientError


class Boto3Client:
    def __init__(
        self, region_name: str = "us-east-1", service_name: str = "secretsmanager"
    ) -> None:
        self.region_name: str = region_name
        self.service_name: str = service_name

        # WHY we dont use default session? ie configuring from aws
        # ref: https://boto3.amazonaws.com/v1/documentation/api/latest/guide/quickstart.html#using-boto3
        # ~Ryster
        session = boto3.session.Session()
        self.client = session.client(  # pyright: ignore[reportUnknownMemberType, reportUnannotatedClassAttribute, reportCallIssue]
            service_name=self.service_name, region_name=self.region_name
        )

    def get_secret(
        self,
        secret_name: str,
    ) -> str | bool | dict[str, Any] | list[Any] | None:  # pyright: ignore[reportExplicitAny]
        try:
            get_secret_value_response = self.client.get_secret_value(
                SecretId=secret_name
            )
        except ClientError as error:
            # For a list of exceptions thrown, see
            # https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html
            raise error

        return get_secret_value_response["SecretString"]


if __name__ == "__main__":
    client = Boto3Client()
    secret = client.get_secret("itau-client-ENVIRONMENT")
    print(secret)
