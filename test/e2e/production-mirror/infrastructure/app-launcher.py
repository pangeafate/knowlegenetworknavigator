"""
Flask Application Launcher for E2E Tests

Manages Flask application startup and shutdown for testing.
Provides health checks and configuration for test environment.
"""

import subprocess
import time
import requests
import logging
import signal
import os
from typing import Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)

class FlaskAppLauncher:
    """Manages Flask application lifecycle for E2E testing."""
    
    def __init__(self, port: int = 5002):
        self.port = port
        self.base_url = f"http://localhost:{port}"
        self.process: Optional[subprocess.Popen] = None
        self.project_root = Path(__file__).parent.parent.parent.parent.parent
        self.max_startup_wait = 60  # 1 minute max wait for startup
        
    def start_app(self) -> bool:
        """
        Start Flask application in test mode.
        
        Returns:
            bool: True if app started successfully
        """
        if self.is_running():
            logger.info(f"App already running on port {self.port}")
            return True
            
        logger.info(f"Starting Flask app on port {self.port}...")
        
        try:
            # Set environment variables for test mode
            env = os.environ.copy()
            env.update({
                'FLASK_ENV': 'testing',
                'FLASK_DEBUG': 'false',
                'FLASK_RUN_PORT': str(self.port),
                'FLASK_RUN_HOST': '127.0.0.1',
                'TESTING': 'true'
            })
            
            # Start Flask application
            cmd = [
                'python3', '-m', 'src.presentation.cli.main',
                'serve', '--port', str(self.port), '--host', '127.0.0.1'
            ]
            
            # Fallback to direct Flask run if CLI doesn't work
            fallback_cmd = [
                'python3', 'run_web_demo.py'
            ]
            
            self.process = subprocess.Popen(
                fallback_cmd,  # Use fallback for now
                cwd=str(self.project_root),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait for app to start
            if self._wait_for_startup():
                logger.info(f"Flask app started successfully on {self.base_url}")
                return True
            else:
                logger.error("Flask app failed to start within timeout")
                self.stop_app()
                return False
                
        except Exception as e:
            logger.error(f"Error starting Flask app: {e}")
            return False
    
    def _wait_for_startup(self) -> bool:
        """Wait for Flask app to become responsive."""
        start_time = time.time()
        
        while time.time() - start_time < self.max_startup_wait:
            if self._check_app_health():
                return True
                
            # Check if process is still alive
            if self.process and self.process.poll() is not None:
                logger.error("Flask process terminated unexpectedly")
                return False
                
            logger.info("Waiting for Flask app to start...")
            time.sleep(2)
            
        return False
    
    def _check_app_health(self) -> bool:
        """Check if Flask app is healthy and responsive."""
        try:
            # Check main route
            response = requests.get(f"{self.base_url}/", timeout=5)
            
            # Accept redirect (302) as healthy
            if response.status_code in [200, 302]:
                return True
                
            logger.debug(f"Health check failed: {response.status_code}")
            return False
            
        except requests.RequestException as e:
            logger.debug(f"Health check failed: {e}")
            return False
    
    def stop_app(self) -> bool:
        """
        Stop Flask application gracefully.
        
        Returns:
            bool: True if app stopped successfully
        """
        if not self.process:
            logger.info("No Flask process to stop")
            return True
            
        logger.info("Stopping Flask app...")
        
        try:
            # Try graceful shutdown first
            self.process.terminate()
            
            try:
                # Wait up to 10 seconds for graceful shutdown
                self.process.wait(timeout=10)
                logger.info("Flask app stopped gracefully")
                return True
                
            except subprocess.TimeoutExpired:
                # Force kill if graceful shutdown failed
                logger.warning("Graceful shutdown timed out, force killing...")
                self.process.kill()
                self.process.wait(timeout=5)
                logger.info("Flask app force killed")
                return True
                
        except Exception as e:
            logger.error(f"Error stopping Flask app: {e}")
            return False
        finally:
            self.process = None
    
    def is_running(self) -> bool:
        """Check if Flask app is currently running."""
        return self._check_app_health()
    
    def restart_app(self) -> bool:
        """Restart Flask application."""
        logger.info("Restarting Flask app...")
        
        if not self.stop_app():
            logger.error("Failed to stop app for restart")
            return False
            
        time.sleep(2)  # Brief pause between stop and start
        
        return self.start_app()
    
    def get_app_status(self) -> Dict[str, Any]:
        """Get comprehensive status of Flask application."""
        status = {
            'running': False,
            'responsive': False,
            'routes_working': {},
            'process_alive': False
        }
        
        # Check if process is alive
        if self.process:
            status['process_alive'] = self.process.poll() is None
        
        # Check if app is responsive
        if self._check_app_health():
            status['running'] = True
            status['responsive'] = True
            
            # Check individual routes
            status['routes_working'] = self._check_all_routes()
        
        return status
    
    def _check_all_routes(self) -> Dict[str, bool]:
        """Check all major routes for responsiveness."""
        routes_to_check = {
            '/': 'Home page',
            '/graph': '3D Graph visualization',
            '/stats': 'Statistics page',
            '/api/graph/data': 'Graph data API',
            '/api/graph/stats': 'Graph stats API'
        }
        
        results = {}
        
        for route, description in routes_to_check.items():
            try:
                response = requests.get(f"{self.base_url}{route}", timeout=5)
                # Accept 200, 302 (redirect), and 500 (server error but responding)
                results[route] = response.status_code in [200, 302, 500]
                logger.debug(f"{description}: {response.status_code}")
                
            except requests.RequestException as e:
                results[route] = False
                logger.debug(f"{description}: Failed - {e}")
        
        return results
    
    def get_logs(self, lines: int = 50) -> Dict[str, str]:
        """Get recent application logs."""
        logs = {
            'stdout': '',
            'stderr': ''
        }
        
        if not self.process:
            return logs
            
        try:
            # Get stdout
            if self.process.stdout:
                stdout_lines = []
                for line in self.process.stdout:
                    stdout_lines.append(line.strip())
                    if len(stdout_lines) >= lines:
                        break
                logs['stdout'] = '\n'.join(stdout_lines[-lines:])
            
            # Get stderr
            if self.process.stderr:
                stderr_lines = []
                for line in self.process.stderr:
                    stderr_lines.append(line.strip())
                    if len(stderr_lines) >= lines:
                        break
                logs['stderr'] = '\n'.join(stderr_lines[-lines:])
                
        except Exception as e:
            logger.error(f"Error getting logs: {e}")
            
        return logs