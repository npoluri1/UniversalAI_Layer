import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext
from ..hpc import HPCEngine
from .base import BaseAgent

logger = logging.getLogger(__name__)


class HPCAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.hpc = HPCEngine(cluster_name=config.agent_id)

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            payload = message.payload
            data_chunks = payload.get("data_chunks", list(range(64)))
            workload = payload.get("workload", "translate")

            tasks = self.hpc.distribute_across_cluster(data_chunks, workload)
            cluster_status = self.hpc.get_cluster_status()

            summary_task = self.hpc.submit_task(
                "aggregate-results",
                {"sources": len(tasks), "target_language": context.language_profile.target_language},
            )

            resp = self.build_response(AgentRole.HPC, {
                "tasks_distributed": len(tasks),
                "tasks_details": [{"id": t.task_id, "name": t.name, "status": t.status.value} for t in tasks[:10]],
                "cluster_status": cluster_status,
                "aggregation": {"task_id": summary_task.task_id, "result": summary_task.result},
                "total_nodes": cluster_status["total_nodes"],
                "gpu_count": cluster_status["gpu_count"],
                "total_flops": cluster_status["total_flops"],
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.HPC, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err
