"""
数据库迁移脚本：为 reports 表添加 content_markdown 和 chapters_json 字段

用于存储完整的 Markdown 报告正文和结构化章节 JSON 数据。
幂等执行：字段已存在时跳过。
"""

import os
import sqlite3
import sys


def get_db_path() -> str:
    """获取数据库路径"""
    db_path = os.environ.get("DATABASE_PATH", "")
    if db_path and os.path.exists(db_path):
        return db_path

    default_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "backend",
        "data",
        "shenbaotong.db"
    )
    return default_path


def column_exists(conn: sqlite3.Connection, table_name: str, column_name: str) -> bool:
    """检查表中是否存在指定列"""
    cursor = conn.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cursor.fetchall()]
    return column_name in columns


def migrate():
    """执行迁移"""
    db_path = get_db_path()
    print(f"数据库路径: {db_path}")

    if not os.path.exists(db_path):
        print(f"错误：数据库文件不存在: {db_path}")
        return False

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()

        # 检查并添加 content_markdown 字段
        if not column_exists(conn, "reports", "content_markdown"):
            print("添加字段: content_markdown TEXT")
            cursor.execute("ALTER TABLE reports ADD COLUMN content_markdown TEXT")
            print("  ✓ content_markdown 添加成功")
        else:
            print("  - content_markdown 字段已存在，跳过")

        # 检查并添加 chapters_json 字段
        if not column_exists(conn, "reports", "chapters_json"):
            print("添加字段: chapters_json TEXT")
            cursor.execute("ALTER TABLE reports ADD COLUMN chapters_json TEXT")
            print("  ✓ chapters_json 添加成功")
        else:
            print("  - chapters_json 字段已存在，跳过")

        conn.commit()
        print("\n迁移完成！")

        # 验证
        cursor.execute("PRAGMA table_info(reports)")
        columns = [row[1] for row in cursor.fetchall()]
        print(f"\nreports表现有字段: {', '.join(columns)}")
        return True

    except Exception as e:
        conn.rollback()
        print(f"迁移失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    success = migrate()
    sys.exit(0 if success else 1)
