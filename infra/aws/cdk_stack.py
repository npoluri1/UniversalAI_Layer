from aws_cdk import (
    Stack, Duration, CfnOutput,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_ecr as ecr,
    aws_ecs_patterns as ecs_patterns,
    aws_elasticloadbalancingv2 as elbv2,
    aws_logs as logs,
    aws_iam as iam,
)
from constructs import Construct


class UniversalAILayerStack(Stack):
    def __init__(self, scope: Construct, id: str, **kwargs):
        super().__init__(scope, id, **kwargs)

        vpc = ec2.Vpc(self, "UniversalAIVpc", max_azs=3, nat_gateways=1)

        cluster = ecs.Cluster(self, "UniversalAICluster", vpc=vpc, cluster_name="universal-ai-cluster")

        repo = ecr.Repository.from_repository_name(self, "UniversalAIRepo", repository_name="universal-ai-layer")

        task_role = iam.Role(self, "UniversalAITaskRole",
            assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AmazonECSTaskExecutionRolePolicy"),
            ])

        log_group = logs.LogGroup(self, "UniversalAILogs", log_group_name="/ecs/universal-ai-layer", retention=logs.RetentionDays.ONE_MONTH)

        task_def = ecs.FargateTaskDefinition(self, "UniversalAITaskDef",
            cpu=1024, memory_limit_mib=2048, execution_role=task_role, task_role=task_role)

        container = task_def.add_container("UniversalAIContainer",
            image=ecs.ContainerImage.from_ecr_repository(repo, tag="latest"),
            port_mappings=[ecs.PortMapping(container_port=8080)],
            environment={"APP_ENV": "production", "PYTHONUNBUFFERED": "1"},
            logging=ecs.LogDriver.aws_logs(stream_prefix="ecs", log_group=log_group),
            health_check=ecs.HealthCheck(
                command=["CMD-SHELL", "python -c 'import urllib.request; urllib.request.urlopen(\"http://localhost:8080/health\")'"],
                interval=Duration.seconds(30), timeout=Duration.seconds(10),
                retries=3, start_period=Duration.seconds(15)),
        )

        fargate_service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self, "UniversalAIService",
            cluster=cluster, task_definition=task_def,
            desired_count=2, public_load_balancer=True,
            listener_port=80,
            assign_public_ip=True,
        )

        fargate_service.target_group.configure_health_check(path="/health")

        CfnOutput(self, "LoadBalancerDNS", value=fargate_service.load_balancer.load_balancer_dns_name)
        CfnOutput(self, "ServiceURL", value=f"http://{fargate_service.load_balancer.load_balancer_dns_name}")
