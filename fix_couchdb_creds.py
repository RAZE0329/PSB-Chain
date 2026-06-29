import re

# Fix docker-compose.yaml
with open('docker-compose.yaml', 'r') as f:
    content = f.read()

content = content.replace('COUCHDB_USER=', 'COUCHDB_USER=admin')
content = content.replace('COUCHDB_PASSWORD=', 'COUCHDB_PASSWORD=adminpw')

with open('docker-compose.yaml', 'w') as f:
    f.write(content)

# Fix base/docker-compose-base.yaml
with open('base/docker-compose-base.yaml', 'r') as f:
    base_content = f.read()

# For each peer, add the username and password env vars right under COUCHDBADDRESS
new_base_content = re.sub(
    r'(CORE_LEDGER_STATE_COUCHDBCONFIG_COUCHDBADDRESS=couch\d:5984)',
    r'\1\n      - CORE_LEDGER_STATE_COUCHDBCONFIG_USERNAME=admin\n      - CORE_LEDGER_STATE_COUCHDBCONFIG_PASSWORD=adminpw',
    base_content
)

with open('base/docker-compose-base.yaml', 'w') as f:
    f.write(new_base_content)
