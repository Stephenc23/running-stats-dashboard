"""Run with: python -m unittest"""
import unittest

from app.db_url import asyncpg_connect_args, normalize_database_url


class HostedDatabaseTest(unittest.TestCase):
    def test_hosted_urls_work_with_asyncpg_and_use_ssl(self):
        for host in ("ep-cool-name-123.us-west-2.aws.neon.tech", "dpg-abc-a.oregon-postgres.render.com"):
            with self.subTest(host):
                url = normalize_database_url(f"postgresql://u:p%25@{host}/app?sslmode=require&channel_binding=require")
                self.assertEqual(url, f"postgresql+asyncpg://u:p%25@{host}/app")
                self.assertEqual(asyncpg_connect_args(url), {"ssl": True})

    def test_local_database_does_not(self):
        self.assertEqual(asyncpg_connect_args("postgresql+asyncpg://postgres:postgres@db:5432/running_stats"), {})


if __name__ == "__main__":
    unittest.main()
