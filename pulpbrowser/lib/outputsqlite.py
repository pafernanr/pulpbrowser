import sqlite3

from pulpbrowser.lib.util import Util


class OutputSQLite:
    def __init__(self, conf):
        self.conf = conf
        self.util = Util(conf.args.debug)
        self._conn = sqlite3.connect(conf.dbfile)
        self._cursor = self._conn.cursor()
        self.create_tables()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    @property
    def connection(self):
        return self._conn

    @property
    def cursor(self):
        return self._cursor

    def commit(self):
        self.connection.commit()

    def close(self, commit=True):
        if commit:
            self.commit()
        self.connection.close()

    def execute(self, sql, params=None):
        self.cursor.execute(sql, params or ())

    def executemany(self, sql, params=None):
        self.cursor.executemany(sql, params or ())

    def fetchall(self):
        return self.cursor.fetchall()

    def fetchone(self):
        return self.cursor.fetchone()

    def query(self, sql, params=None):
        self.cursor.execute(sql, params or ())
        return self.fetchall()

    def create_tables(self):
        self.execute("""SELECT name FROM sqlite_master
                     WHERE type='table' AND name='tasks';""")
        if not self.fetchone():
            self.create_pulp_core_task()
            self.create_pulp_core_taskgroup()
            self.create_pulp_core_progressreport()
            self.create_pulp_core_groupprogressreport()

    def insert_multi(self, dtype, rows):
        if dtype == "core_task":
            self.insert_pulp_core_task(rows)
        elif dtype == "core_taskgroup":
            self.insert_pulp_core_taskgroup(rows)
        elif dtype == "core_progressreport":
            self.insert_pulp_core_progressreport(rows)
        elif dtype == "core_groupprogressreport":
            self.insert_pulp_core_groupprogressreport(rows)
        else:
            print(f"ERROR: Unknown table '{dtype}'")

    def create_pulp_core_task(self):
        self.execute("""CREATE TABLE IF NOT EXISTS pulp_core_task (
        pulp_id TEXT,
        pulp_created INTEGER,
        pulp_last_updated INTEGER,
        state TEXT,
        name TEXT,
        started_at INTEGER,
        finished_at INTEGER,
        error TEXT,
        worker_id TEXT,
        parent_task_id TEXT,
        task_group_id TEXT,
        logging_cid TEXT,
        reserved_resources_record TEXT,
        pulp_domain_id TEXT,
        versions TEXT,
        unblocked_at INTEGER,
        deferred TEXT,
        immediate TEXT
        )""")
        self.execute("CREATE INDEX pulp_core_task_pulp_id \
                     ON pulp_core_task(pulp_id)")
        self.commit()

    def create_pulp_core_taskgroup(self):
        self.execute("""CREATE TABLE IF NOT EXISTS pulp_core_taskgroup (
        pulp_id TEXT,
        pulp_created INTEGER,
        pulp_last_updated INTEGER,
        description TEXT,
        all_tasks_dispatched TEXT,
        pulp_domain_id TEXT
        )""")
        self.execute("CREATE INDEX pulp_core_taskgroup_pulp_id \
                     ON pulp_core_taskgroup(pulp_id)")
        self.commit()

    def create_pulp_core_progressreport(self):
        self.execute("""CREATE TABLE IF NOT EXISTS pulp_core_progressreport (
        pulp_id TEXT,
        pulp_created INTEGER,
        pulp_last_updated INTEGER,
        message TEXT,
        state TEXT,
        total TEXT,
        done TEXT,
        suffix TEXT,
        task_id TEXT,
        code TEXT
        )""")
        self.execute("CREATE INDEX pulp_core_progressreport_pulp_id \
                     ON pulp_core_progressreport(pulp_id)")
        self.commit()

    def create_pulp_core_groupprogressreport(self):
        self.execute("""CREATE TABLE IF NOT EXISTS
        pulp_core_groupprogressreport (
        pulp_id TEXT,
        pulp_created INTEGER,
        pulp_last_updated INTEGER,
        message TEXT,
        code TEXT,
        total TEXT,
        done TEXT,
        suffix TEXT,
        task_group_id TEXT
        )""")
        self.execute("CREATE INDEX pulp_core_groupprogressreport_pulp_id \
                     ON pulp_core_groupprogressreport(pulp_id)")
        self.commit()

    def insert_pulp_core_task(self, values):
        query = "INSERT INTO pulp_core_task VALUES \
            (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
        self.util.debug("D", query + ", " + str(values))
        self.executemany(query, values)
        self.commit()

    def insert_pulp_core_taskgroup(self, values):
        query = "INSERT INTO pulp_core_taskgroup VALUES \
            (?,?,?,?,?,?)"
        self.util.debug("D", query + ", " + str(values))
        self.executemany(query, values)
        self.commit()

    def insert_pulp_core_progressreport(self, values):
        query = "INSERT INTO pulp_core_progressreport VALUES \
            (?,?,?,?,?,?,?,?,?,?)"
        self.util.debug("D", query + ", " + str(values))
        self.executemany(query, values)
        self.commit()

    def insert_pulp_core_groupprogressreport(self, values):
        query = "INSERT INTO pulp_core_groupprogressreport VALUES \
            (?,?,?,?,?,?,?,?,?)"
        self.util.debug("D", query + ", " + str(values))
        self.executemany(query, values)
        self.commit()
