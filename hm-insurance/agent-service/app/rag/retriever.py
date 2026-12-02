from langchain_milvus import Milvus
from pymilvus import Function, FunctionType

from app.infra.database import AsyncSessionFactory
from app.rag.models import ParentChunk
from app.rag.repository import ParentChunkRepository
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_reranker(query: str) -> Function:
    """milvus的reranker function，这里采用ali的重排模型"""
    logger.info("开始创建重排序器...")
    return Function(
        name="dashscope_semantic_ranker",
        input_field_names=["text"],
        function_type=FunctionType.RERANK,
        params={
            "reranker": "model",
            "provider": "ali",
            "model_name": "gte-rerank-v2",
            "queries": [query],
            "max_client_batch_size": 5
        },
    )


class ParentChunkRetriever:

    def __init__(self, vector_store: Milvus):
        self.vector_store = vector_store
        logger.info("RAG Retriever 初始化完成✅️")

    async def retrieve(self, query: str, k: int, product_id: int) -> list[ParentChunk]:
        logger.info(f"进入Retriever,开始召回文档\nparams: {query, k, product_id}")

        # 1.在指定产品内混合检索并重排，得到子块
        child_chunks = await self.vector_store.asimilarity_search(
            query,
            k,
            fetch_k=10,
            expr=f'product_id == {product_id}',
            reranker=create_reranker(query)
        )

        logger.info(f"召回子块完成✅️ len={len(child_chunks)}")

        # 2.提取parent_id，并按照召回顺序去重
        parent_ids = list(
            dict.fromkeys(
                [child.metadata["parent_id"] for child in child_chunks]
            )
        )
        logger.info(f"提取parent_id完成✅️ parent_ids={parent_ids}")

        if not parent_ids:
            return []

        # 3.根据parent_id批量查询父块
        async with AsyncSessionFactory() as session:
            repository = ParentChunkRepository(session)
            parent_chunks = await repository.list_by_ids(parent_ids)
        logger.info(f"查询父块完成✅️ len={len(parent_chunks)}")

        # 4.按照子块召回顺序组装父文档
        parent_chunk_map = {
            str(parent.id): parent
            for parent in parent_chunks
        }

        return [
            parent_chunk_map[parent_id]
            for parent_id in parent_ids
        ]
