#!/bin/bash
supervisorctl stop nox_selfheal; rm -f /etc/supervisor/conf.d/nox_selfheal.conf; supervisorctl reread; supervisorctl update; supervisorctl status | grep -c RUNNING
