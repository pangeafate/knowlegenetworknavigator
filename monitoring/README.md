# Simple Monitoring

Basic health checking for Knowledge Network Navigator.

## Usage

Check if all essential services are running:

```bash
./health-check.sh
```

## Services Monitored

- **Main Application** (localhost:5001)
- **Neo4j Database** (localhost:7474) 
- **Qdrant Vector DB** (localhost:6333)

That's it! Simple and effective.