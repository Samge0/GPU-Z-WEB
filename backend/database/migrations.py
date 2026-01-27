# Database Migrations
# This file can be used for future database schema migrations
import asyncio
from backend.database.database import Database


async def migrate():
    """Run database migrations"""
    db = Database()
    await db.init_db()
    print("Database initialized successfully")


if __name__ == "__main__":
    asyncio.run(migrate())
