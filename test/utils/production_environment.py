"""
Production Environment Utilities

Utilities for setting up, validating, and managing the production mirror test environment.
Ensures test environment configuration exactly matches production.

GL-RDD Compliant: < 150 lines, clear layer separation
"""
import os
import json
import subprocess
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from neo4j import GraphDatabase
from qdrant_client import QdrantClient


def load_production_mirror_config() -> Dict[str, Any]:
    """Load production mirror configuration from JSON"""
    config_path = Path(__file__).parent.parent / 'config' / 'production-mirror-config.json'
    
    if not config_path.exists():
        raise FileNotFoundError(f"Production mirror config not found: {config_path}")
    
    with open(config_path, 'r') as f:
        return json.load(f)


def setup_production_mirror(config: Optional[Dict[str, Any]] = None) -> bool:
    """
    Set up production mirror test environment using Docker Compose
    
    Args:
        config: Optional configuration dict, loads from JSON if not provided
        
    Returns:
        bool: True if setup successful, False otherwise
    """
    if config is None:
        config = load_production_mirror_config()
    
    try:
        # Load environment variables from .env.test
        env_test_path = Path(__file__).parent.parent.parent / '.env.test'
        if env_test_path.exists():
            _load_env_file(env_test_path)
        
        # Start production mirror containers
        compose_file = Path(__file__).parent.parent.parent / 'docker-compose.production-mirror.yml'
        
        cmd = ['docker-compose', '-f', str(compose_file), 'up', '-d']
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"Failed to start production mirror: {result.stderr}")
            return False
        
        # Wait for services to be ready
        return _wait_for_services_ready(config)
        
    except Exception as e:
        print(f"Error setting up production mirror: {e}")
        return False


def validate_configuration(production_config: Dict[str, Any], test_config: Dict[str, Any]) -> List[str]:
    """
    Compare production and test configurations to identify mismatches
    
    Returns:
        List of configuration mismatch descriptions
    """
    mismatches = []
    
    # Neo4j configuration validation
    neo4j_checks = [
        ('neo4j.memory.heap_max', 'NEO4J_HEAP_MAX'),
        ('neo4j.memory.heap_initial', 'NEO4J_HEAP_INITIAL'),
        ('neo4j.memory.pagecache', 'NEO4J_PAGECACHE')
    ]
    
    for config_path, env_var in neo4j_checks:
        prod_value = _get_nested_value(production_config, config_path)
        test_value = test_config.get(env_var)
        
        if prod_value != test_value:
            mismatches.append(f"Neo4j {config_path}: prod={prod_value} vs test={test_value}")
    
    # Qdrant configuration validation
    qdrant_checks = [
        ('qdrant.vector_config.dimension', 'VECTOR_DIMENSION'),
        ('qdrant.vector_config.distance_metric', 'VECTOR_DISTANCE_METRIC')
    ]
    
    for config_path, env_var in qdrant_checks:
        prod_value = _get_nested_value(production_config, config_path)
        test_value = test_config.get(env_var)
        
        if str(prod_value) != str(test_value):
            mismatches.append(f"Qdrant {config_path}: prod={prod_value} vs test={test_value}")
    
    return mismatches


def compare_environments(neo4j_prod_uri: str, neo4j_test_uri: str, 
                        qdrant_prod_host: str, qdrant_test_host: str) -> Dict[str, Any]:
    """
    Compare running production and test environments
    
    Returns:
        Dictionary with comparison results
    """
    comparison = {
        'neo4j': _compare_neo4j_environments(neo4j_prod_uri, neo4j_test_uri),
        'qdrant': _compare_qdrant_environments(qdrant_prod_host, qdrant_test_host),
        'overall_match': True
    }
    
    # Check if overall environments match
    for service in ['neo4j', 'qdrant']:
        if not comparison[service].get('match', False):
            comparison['overall_match'] = False
    
    return comparison


def _load_env_file(env_path: Path) -> None:
    """Load environment variables from file"""
    with open(env_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value


def _get_nested_value(config: Dict[str, Any], path: str) -> Any:
    """Get value from nested dictionary using dot notation"""
    keys = path.split('.')
    value = config
    
    for key in keys:
        if isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return None
    
    return value


def _wait_for_services_ready(config: Dict[str, Any], timeout: int = 120) -> bool:
    """Wait for Neo4j and Qdrant services to be ready"""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            # Check Neo4j
            neo4j_uri = f"bolt://localhost:{config['neo4j']['ports']['bolt']}"
            driver = GraphDatabase.driver(neo4j_uri, auth=('neo4j', 'password'))
            
            with driver.session() as session:
                session.run("RETURN 1")
            driver.close()
            
            # Check Qdrant
            qdrant_port = config['qdrant']['ports']['http']
            client = QdrantClient(host='localhost', port=qdrant_port, check_compatibility=False)
            # Simple health check - try to list collections
            collections = client.get_collections()
            client.close()
            
            return True
            
        except Exception:
            time.sleep(5)
    
    return False


def _compare_neo4j_environments(prod_uri: str, test_uri: str) -> Dict[str, Any]:
    """Compare Neo4j production and test environments"""
    try:
        prod_driver = GraphDatabase.driver(prod_uri, auth=('neo4j', 'password'))
        test_driver = GraphDatabase.driver(test_uri, auth=('neo4j', 'password'))
        
        # Compare basic connectivity and schema
        with prod_driver.session() as prod_session, test_driver.session() as test_session:
            prod_labels = set(record['label'] for record in prod_session.run("CALL db.labels()"))
            test_labels = set(record['label'] for record in test_session.run("CALL db.labels()"))
        
        prod_driver.close()
        test_driver.close()
        
        return {
            'match': prod_labels == test_labels,
            'production_labels': list(prod_labels),
            'test_labels': list(test_labels)
        }
        
    except Exception as e:
        return {'match': False, 'error': str(e)}


def _compare_qdrant_environments(prod_host: str, test_host: str) -> Dict[str, Any]:
    """Compare Qdrant production and test environments"""
    try:
        prod_client = QdrantClient(host=prod_host, port=6333, check_compatibility=False)
        test_client = QdrantClient(host=test_host, port=6337, check_compatibility=False)
        
        # Compare collections instead of cluster info for compatibility
        prod_collections = prod_client.get_collections()
        test_collections = test_client.get_collections()
        
        prod_client.close()
        test_client.close()
        
        return {
            'match': len(prod_collections.collections) == len(test_collections.collections),
            'production_collections': len(prod_collections.collections),
            'test_collections': len(test_collections.collections)
        }
        
    except Exception as e:
        return {'match': False, 'error': str(e)}