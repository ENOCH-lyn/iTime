import asyncio
import sys

from alembic import context
from sqlalchemy.engine import Connection

from itime.account_deletion import models as account_deletion_models  # noqa: F401
from itime.admin import models as admin_models  # noqa: F401
from itime.ai import action_proposals as ai_action_proposals  # noqa: F401
from itime.ai import conversation_models as ai_conversation_models  # noqa: F401
from itime.ai import governance_models as ai_governance_models  # noqa: F401
from itime.ai import models as ai_models  # noqa: F401
from itime.auth import models as auth_models  # noqa: F401
from itime.calendar import models as calendar_models  # noqa: F401
from itime.config import get_settings
from itime.data_export import models as data_export_models  # noqa: F401
from itime.database import Base, Database
from itime.execution import models as execution_models  # noqa: F401
from itime.learning import models as learning_models  # noqa: F401
from itime.planning import models as planning_models  # noqa: F401
from itime.quota import models as quota_models  # noqa: F401
from itime.review import models as review_models  # noqa: F401
from itime.sync import models as sync_models  # noqa: F401
from itime.tasks import models as task_models  # noqa: F401

target_metadata = Base.metadata


def apply_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def online() -> None:
    database = Database(get_settings())
    try:
        async with database.engine.connect() as connection:
            # 防止两个发布进程同时迁移；短等待，不能无限挂住部署。
            await connection.exec_driver_sql("SET lock_timeout = '5s'")
            await connection.exec_driver_sql("SELECT pg_advisory_lock(84696301)")
            await connection.commit()
            try:
                await connection.run_sync(apply_migrations)
            finally:
                await connection.exec_driver_sql("SELECT pg_advisory_unlock(84696301)")
                await connection.commit()
    finally:
        await database.close()


if context.is_offline_mode():
    context.configure(
        dialect_name="postgresql", target_metadata=target_metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(online())
