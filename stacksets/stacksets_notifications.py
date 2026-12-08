from aws_cdk import (
    CfnOutput,
    Stack,
    aws_events as _events,
    aws_events_targets as _targets,
    aws_sns as _sns
)

from constructs import Construct


class StacksetsNotifications(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        topic = _sns.Topic(
            self, 'topic',
            topic_name = 'stacksets-inspector-findings'
        )

        rule = _events.Rule(
            self, 'rule',
            event_pattern = _events.EventPattern(
                source = ['aws.inspector2'],
                detail_type = ['Inspector2 Finding']
            )
        )
        rule.add_target(_targets.SnsTopic(topic))

        CfnOutput(
            self, 'InspectorFindingsTopicArn',
            value = topic.topic_arn,
            description = 'SNS topic ARN to add to the chat channel notifications'
        )
