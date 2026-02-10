import csv
import datetime
import operator
import os
import re

from pulpbrowser.lib.configuration import Conf
from pulpbrowser.lib.outputhtml import OutputHtml
from pulpbrowser.lib.outputsqlite import OutputSQLite
from pulpbrowser.lib.util import Util


class PulpBrowser:

    def __init__(self):
        self.conf = Conf()
        self.db = OutputSQLite(self.conf)
        self.util = Util(self.conf.args.debug)
        self.get_pulpcore_schema()
        self.schema_version = self.get_schema_version()

    def get_pulpcore_schema(self):
        self.conf.pulpcoredata['core_task'] = {
            'inputfile': "/sos_commands/pulpcore/core_task",
            'sortby': 'started_at',
            'reverse': False,
            'dates': ['started_at', 'finished_at', 'pulp_created',
                      'pulp_last_updated', 'unblocked_at'],
            'json': [],
            'headers': [
                'pulp_id', 'pulp_created', 'pulp_last_updated', 'state',
                'name', 'started_at', 'finished_at', 'error', 'worker_id',
                'parent_task_id', 'task_group_id', 'logging_cid',
                'reserved_resources_record', 'pulp_domain_id', 'versions',
                'unblocked_at']
        }
        self.conf.pulpcoredata['core_taskgroup'] = {
            'inputfile': "/sos_commands/pulpcore/core_taskgroup",
            'sortby': 'pulp_created',
            'reverse': False,
            'dates': ['pulp_created', 'pulp_last_updated'],
            'json': [],
            'headers': [
                'pulp_id', 'pulp_created', 'pulp_last_updated', 'description',
                'all_tasks_dispatched', 'pulp_domain_id']
        }
        self.conf.pulpcoredata['core_progressreport'] = {
            'inputfile': "/sos_commands/pulpcore/core_progressreport",
            'sortby': 'pulp_created',
            'reverse': False,
            'dates': ['pulp_created', 'pulp_last_updated'],
            'json': [],
            'headers': [
                'pulp_id', 'pulp_created', 'pulp_last_updated', 'message',
                'state', 'total', 'done', 'suffix', 'task_id', 'code']
        }
        self.conf.pulpcoredata['core_groupprogressreport'] = {
            'inputfile': "/sos_commands/pulpcore/core_groupprogressreport",
            'sortby': 'pulp_created',
            'reverse': False,
            'dates': ['pulp_created', 'pulp_last_updated'],
            'json': [],
            'headers': [
                'pulp_id', 'pulp_created', 'pulp_last_updated', 'message',
                'code', 'total', 'done', 'suffix', 'task_group_id']
        }

    def get_schema_version(self):
        v = 0
        with open(f"{self.conf.args.sosreport_path}/installed-rpms",
                  "r", encoding="utf-8") as f:
            v = re.search(
                r'python.*-pulpcore-([0-9]\.[0-9]{2})\.',  # noqa: E501
                f.read()).group(1)
        return float(v)

    def read_pulp(self, dtype):
        multi = []
        i = 0
        inputfile = (self.conf.args.sosreport_path
                     + self.conf.pulpcoredata[dtype]['inputfile'])
        if os.path.islink(inputfile):
            self.util.debug(
                "W",
                f"read_pulp: {self.conf.pulpcoredata[dtype]['inputfile']} "
                f"was truncated by sosreport. Some {dtype} may be missing.")
        try:
            sort = (self.conf.pulpcoredata[dtype]['headers']
                    .index(self.conf.pulpcoredata[dtype]['sortby']))
            reverse = self.conf.pulpcoredata[dtype]['reverse']
            headers = self.conf.pulpcoredata[dtype]['headers']
            datefields = self.conf.pulpcoredata[dtype]['dates']
            with open(inputfile, "r+", encoding="utf-8") as csv_file:
                reader = csv.reader(csv_file, delimiter=";")
                next(reader)  # discard header line (or truncated first line)
                sreader = sorted(reader, key=operator.itemgetter(sort),
                                 reverse=reverse)
            for i, dline in enumerate(sreader):
                for h, header in enumerate(headers):
                    if header in datefields:
                        dline[h] = (self.util.change_timezone(
                            self.conf.sos['timezone'], f"{dline[h]}00"))
                if dtype == "core_task":
                    while len(dline) < 18:
                        dline.append("")
                multi.append(dline)
                if i > 999 and i % 1000 == 0:  # insert every 1000 records
                    self.db.insert_multi(dtype, multi)
                    multi = []
            csv_file.close()
        except Exception as e:  # noqa F841
            with open(inputfile, "r+", encoding="utf-8") as f:
                lines = f.readlines()
                for line in lines[2:len(lines)-2]:
                    i = i + 1
                    row = []
                    for field in line.split("|"):
                        row.append(field.strip())
                    if dtype == "core_task":
                        while len(row) < 18:
                            row.append("")
                    multi.append(row)
                    if i > 999 and i % 1000 == 0:  # insert every 1000 records
                        self.sqlite.insert_multi(dtype, multi)
                        multi = []
        if len(multi) > 0:
            self.db.insert_multi(dtype, multi)
            multi = []

    def get_tasks(self, parent=None):
        where = ""
        if parent:
            where = f" AND parent_task_id = '{parent}'"
        rows = self.db.query(
            f"""SELECT pulp_id, parent_task_id, name,
             started_at, finished_at,
             SUM(ROUND((JULIANDAY(finished_at)
                        - JULIANDAY(started_at)) * 86400)),
             state
             name
             FROM pulp_core_task
             WHERE
               started_at BETWEEN '{self.conf.args.date_from}'
               AND '{self.conf.args.date_to}'
               {where}
             ORDER BY started_at
            """)
        for r in rows:
            print(r)
            self.get_tasks(r[1])

    def main(self):
        if self.conf.args.last_n_days:
            dto = self.util.date_from_string(self.conf.sos['localtime'])
            dfrom = dto - datetime.timedelta(days=self.conf.args.last_n_days)
            self.conf.args.date_from = dfrom
            self.conf.args.date_to = dto
        else:
            dfrom = self.conf.args.date_from
            dto = self.conf.args.date_to

        for d in ['core_task', 'core_taskgroup', 'core_progressreport',
                  'core_groupprogressreport']:
            self.read_pulp(d)
        self.get_tasks()
