#!/bin/bash
cd ~/linuxguard || exit 1
rm -f linuxguard.db
: > live_auth.log
: > events.log
echo "Demo data cleared."
