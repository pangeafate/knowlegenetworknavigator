# Error Logging & Handling Framework

_Comprehensive error management strategy for the Knowledge Network Navigator's distributed 3D visualization system_

## Philosophy

Error handling in a real-time 3D visualization system requires balancing user experience, system stability, and debugging capability. Errors must be caught gracefully, logged comprehensively, and recovered from intelligently without disrupting the immersive experience.

## Core Principles

### The Five Pillars of Error Management

1. **Fail Gracefully, Never Silently** - Every error logged, users receive feedback, system maintains state
2. **Contextual Error Information** - State snapshots, user actions, system conditions
3. **Progressive Error Recovery** - Auto-recovery → degraded functionality → controlled restart
4. **Structured Logging** - Consistent format, machine/human readable
5. **Performance-Aware Logging** - Async for render loop, batched transmission, error sampling

## Error Taxonomy

### Severity Levels & Domains

```typescript
enum ErrorSeverity {
  DEBUG = 0,      // Development information
  INFO = 1,       // Normal operational messages  
  WARNING = 2,    // Recoverable issues
  ERROR = 3,      // Errors requiring intervention
  CRITICAL = 4,   // System-threatening errors
  FATAL = 5       // Unrecoverable errors
}

enum ErrorDomain {
  RENDERING = 'RENDER',    // Three.js/WebGL errors
  NETWORK = 'NET',        // API communication errors
  DATABASE = 'DB',        // Neo4j/Qdrant errors
  VALIDATION = 'VAL',     // Data validation errors
  BUSINESS = 'BIZ',       // Business logic errors
  SECURITY = 'SEC',       // Security-related errors
  PERFORMANCE = 'PERF',   // Performance degradation
  INTEGRATION = 'INT'     // Third-party service errors
}
```

## Technology-Specific Error Handling

### Three.js / WebGL Layer

#### Context Loss Recovery Pattern

```javascript
class WebGLErrorHandler {
  setupContextHandlers() {
    const canvas = this.renderer.domElement;
    
    canvas.addEventListener('webglcontextlost', (event) => {
      event.preventDefault();
      ErrorLogger.critical('WebGL context lost', {
        domain: ErrorDomain.RENDERING,
        memory: performance.memory,
        timestamp: Date.now()
      });
      
      this.graph.pauseAnimation();
      UIFeedback.show('Graphics error detected. Attempting recovery...');
      setTimeout(() => this.attemptRecovery(), 1000);
    });
    
    canvas.addEventListener('webglcontextrestored', () => {
      this.graph.reinitialize();
      this.graph.resumeAnimation();
      UIFeedback.show('Graphics recovered successfully');
    });
  }
}
```

#### Render Loop Error Boundary

```javascript
class RenderLoopErrorBoundary {
  constructor(maxErrors = 10, timeWindow = 5000) {
    this.errorTimestamps = [];
    this.maxErrors = maxErrors;
    this.timeWindow = timeWindow;
  }

  wrapRenderLoop(renderFunction) {
    return () => {
      try {
        renderFunction();
      } catch (error) {
        const now = Date.now();
        this.errorTimestamps = this.errorTimestamps.filter(
          ts => now - ts < this.timeWindow
        );
        this.errorTimestamps.push(now);
        
        if (this.errorTimestamps.length > this.maxErrors) {
          ErrorLogger.critical('Render loop critical failure');
          this.graph.emergencyStop();
        } else {
          ErrorLogger.warning('Render loop error (recoverable)');
          requestAnimationFrame(this.wrapRenderLoop(renderFunction));
        }
      }
    };
  }
}
```

### API Error Handling

#### Flask Global Handler

```python
from flask import Flask, request, jsonify
import traceback
from datetime import datetime

app = Flask(__name__)

@app.errorhandler(Exception)
def global_exception_handler(exc: Exception):
    error_id = generate_error_id()
    
    error_logger.log_error('ERROR', str(exc), {
        'error_id': error_id,
        'path': request.path,
        'method': request.method,
        'traceback': traceback.format_exc()
    })
    
    return jsonify({
        'error': 'Internal server error',
        'error_id': error_id,
        'timestamp': datetime.utcnow().isoformat()
    }), 500
```

#### Circuit Breaker Pattern

```javascript
class CircuitBreaker {
  constructor(options = {}) {
    this.failureThreshold = options.failureThreshold || 5;
    this.resetTimeout = options.resetTimeout || 60000;
    this.state = 'CLOSED';
    this.failures = 0;
    this.nextAttempt = Date.now();
  }

  async execute(fn, fallback) {
    if (this.state === 'OPEN') {
      if (Date.now() < this.nextAttempt) {
        if (fallback) return fallback();
        throw new Error('Service temporarily unavailable');
      }
      this.state = 'HALF_OPEN';
    }

    try {
      const result = await fn();
      this.onSuccess();
      return result;
    } catch (error) {
      this.onFailure();
      throw error;
    }
  }

  onSuccess() {
    this.failures = 0;
    if (this.state === 'HALF_OPEN') {
      this.state = 'CLOSED';
    }
  }

  onFailure() {
    this.failures++;
    if (this.failures >= this.failureThreshold) {
      this.state = 'OPEN';
      this.nextAttempt = Date.now() + this.resetTimeout;
    }
  }
}
```

### Database Error Handling

#### Neo4j Retry Logic

```python
class Neo4jErrorHandler:
    def execute_with_retry(self, tx_function, *args, **kwargs):
        for attempt in range(self.max_retries):
            try:
                with self.driver.session() as session:
                    return session.write_transaction(tx_function, *args, **kwargs)
                    
            except ServiceUnavailable:
                self.log_error('SERVICE_UNAVAILABLE', attempt)
            except SessionExpired:
                self.log_error('SESSION_EXPIRED', attempt)
            except TransientError:
                self.log_error('TRANSIENT_ERROR', attempt)
            except ConstraintError:
                self.log_error('CONSTRAINT_VIOLATION')
                raise  # Don't retry constraints
                
            if attempt < self.max_retries - 1:
                time.sleep(self.backoff_factor ** attempt)
        
        raise Exception(f'All {self.max_retries} retries exhausted')
```

#### Qdrant Fallback Strategy

```python
class QdrantErrorHandler:
    async def execute_with_fallback(self, primary_op, fallback_op=None, cache_key=None):
        try:
            result = await primary_op()
            if cache_key:
                await self.cache_result(cache_key, result)
            return result
            
        except Exception as e:
            self.error_logger.log('Qdrant operation failed', {
                'operation': primary_op.__name__,
                'has_fallback': fallback_op is not None
            })
            
            if fallback_op:
                return await fallback_op()
            raise
```

### Backend Error Boundaries

#### Flask Error Handler

```python
import time
import traceback
from flask import request, jsonify

class FlaskErrorBoundary:
    def __init__(self, app):
        self.app = app
        self.error_count = 0
        self.last_error_time = None
        self.setup_handlers()
    
    def setup_handlers(self):
        @self.app.errorhandler(500)
        def handle_internal_error(error):
            now = time.time()
            self.error_count += 1
            
            error_logger.log_error({
                'severity': 'ERROR',
                'domain': 'FLASK',
                'message': str(error),
                'stack': traceback.format_exc(),
                'error_count': self.error_count,
                'path': request.path
            })
            
            self.last_error_time = now
            
            if self.error_count >= 3:
                return self.show_fallback_ui()
            else:
                return self.attempt_recovery(error)
    
    def attempt_recovery(self, error):
        # Log recovery attempt
        error_logger.info('Attempting error recovery')
        return jsonify({
            'error': 'Service temporarily unavailable',
            'retry_after': 2
        }), 503
    
    def show_fallback_ui(self):
        return jsonify({
            'error': 'Service degraded - using fallback mode'
        }), 503
```

## Structured Logging Format

### Log Entry Schema

```typescript
interface LogEntry {
  // Required
  timestamp: string;        // ISO 8601
  severity: ErrorSeverity;
  domain: ErrorDomain;
  message: string;
  
  // Context
  errorId?: string;
  userId?: string;
  sessionId?: string;
  requestId?: string;
  
  // Error details
  error?: {
    type: string;
    message: string;
    stack?: string;
    code?: string;
  };
  
  // System state
  system?: {
    memory?: MemoryInfo;
    renderFPS?: number;
    nodeCount?: number;
  };
  
  // User action
  userAction?: {
    type: string;
    target?: string;
    coordinates?: [number, number, number];
  };
  
  // Performance
  performance?: {
    duration?: number;
    renderTime?: number;
    queryTime?: number;
  };
}
```

### Log Aggregation

```javascript
class ErrorAggregator {
  constructor(options = {}) {
    this.buffer = [];
    this.bufferSize = options.bufferSize || 100;
    this.flushInterval = options.flushInterval || 5000;
    this.startFlushing();
  }

  log(entry) {
    this.buffer.push(entry);
    if (this.buffer.length >= this.bufferSize) {
      this.flush();
    }
  }

  async flush() {
    const entries = [...this.buffer];
    this.buffer = [];
    
    try {
      await fetch('/api/logs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ logs: entries })
      });
    } catch (error) {
      this.buffer.unshift(...entries); // Re-add on failure
    }
  }
}
```

## Error Recovery Strategies

### Graceful Degradation

```javascript
class DegradationManager {
  levels = {
    FULL: 0,      // All features enabled
    REDUCED: 1,   // Disable animations, reduce quality
    MINIMAL: 2,   // Basic functionality only
    STATIC: 3,    // Static view, no interactions
    FALLBACK: 4   // Text-only fallback
  };

  degrade() {
    switch(++this.currentLevel) {
      case this.levels.REDUCED:
        this.graph.setParticlesEnabled(false);
        this.renderer.setPixelRatio(1);
        this.graph.setMaxNodes(500);
        break;
        
      case this.levels.MINIMAL:
        this.graph.setAnimationsEnabled(false);
        this.graph.useSimpleMaterials();
        this.graph.setMaxNodes(200);
        break;
        
      case this.levels.STATIC:
        this.graph.stopSimulation();
        this.graph.setInteractionsEnabled(false);
        break;
        
      case this.levels.FALLBACK:
        this.graph.hide();
        this.showTextFallback();
        break;
    }
    
    ErrorLogger.warning(`System degraded to level ${this.currentLevel}`);
  }
}
```

### Auto-Recovery Mechanisms

```javascript
class AutoRecovery {
  recoveryStrategies = [
    () => this.clearCache(),
    () => this.reconnectWebSocket(),
    () => this.reloadGraphData(),
    () => this.resetVisualization(),
    () => window.location.reload()
  ];

  async attemptRecovery(error) {
    for (const strategy of this.recoveryStrategies) {
      if (!this.attemptedStrategies.has(strategy.name)) {
        try {
          const success = await strategy.call(this, error);
          if (success) {
            ErrorLogger.info(`Recovery successful: ${strategy.name}`);
            return true;
          }
          this.attemptedStrategies.add(strategy.name);
        } catch (e) {
          ErrorLogger.error(`Recovery failed: ${strategy.name}`);
        }
      }
    }
    return false;
  }
}
```

## Performance Monitoring

### Error Impact Tracking

```javascript
class PerformanceErrorMonitor {
  constructor() {
    this.metrics = { fps: [], memory: [], errorRate: [] };
    this.thresholds = {
      minFPS: 30,
      maxMemory: 500 * 1024 * 1024,
      maxErrorRate: 0.01
    };
  }

  checkThresholds() {
    const violations = [];
    const avgFPS = this.average(this.metrics.fps);
    const maxMemory = Math.max(...this.metrics.memory);
    const avgErrorRate = this.average(this.metrics.errorRate);
    
    if (avgFPS < this.thresholds.minFPS) {
      violations.push({ metric: 'FPS', value: avgFPS });
    }
    if (maxMemory > this.thresholds.maxMemory) {
      violations.push({ metric: 'Memory', value: maxMemory });
    }
    if (avgErrorRate > this.thresholds.maxErrorRate) {
      violations.push({ metric: 'ErrorRate', value: avgErrorRate });
    }
    
    if (violations.length > 0) {
      DegradationManager.degrade();
      this.sendAlert({ type: 'PERFORMANCE_DEGRADATION', violations });
    }
  }
}
```

## Best Practices Checklist

### Error Handling Guidelines

1. **Never Swallow Errors**
   - Log all errors with context
   - Use appropriate severity levels
   - Include state snapshots

2. **User Experience First**
   - Show friendly error messages
   - Provide recovery options
   - Maintain partial functionality

3. **Performance Considerations**
   - Async logging in render loops
   - Batch log transmissions
   - Sample high-frequency errors

4. **Security Awareness**
   - Never log sensitive data
   - Sanitize user input
   - Use error IDs in responses

5. **Debugging Support**
   - Include reproduction context
   - Correlate with user actions
   - Maintain error history

### Testing Error Scenarios

```python
def test_webgl_context_recovery():
    """Test recovery from WebGL context loss"""
    # Simulate context loss in test environment
    graph.simulate_context_loss()
    assert graph.is_rendering() == True

def test_memory_pressure_degradation():
    """Test graceful degradation under memory pressure"""
    graph.set_data(generate_large_dataset(10000))
    assert graph.get_quality_level() < 1.0

def test_api_retry_mechanism():
    """Test API retry functionality"""
    mock_api.fail_next(2)
    result = api_client.fetch_data()
    assert mock_api.get_call_count() == 3
    assert result is not None
```

## Standard Error Codes

```
RENDER-001: WebGL context lost
RENDER-002: Shader compilation failed  
RENDER-003: Texture loading failed
RENDER-004: Memory limit exceeded

NET-001: Connection timeout
NET-002: Request failed
NET-003: WebSocket disconnected
NET-004: Rate limit exceeded

DB-001: Query timeout
DB-002: Connection lost
DB-003: Transaction failed
DB-004: Constraint violation

VAL-001: Invalid input format
VAL-002: Missing required field
VAL-003: Value out of range
VAL-004: Type mismatch
```

---

_Flask Framework Version 1.0.0 - Comprehensive error management for Python Flask + 3D visualization systems_