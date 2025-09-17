#!/usr/bin/env python3
"""
Redis Connection Test for Atlas Data Platform

This script tests Redis connectivity and validates that all Redis operations
used by the Atlas platform are working correctly.

Usage:
    python test_redis.py

Requirements:
    - Redis server running on localhost:6379 (or configured in .env)
    - Python packages: redis, pydantic-settings
"""

import redis
import sys
import os
import time
from datetime import datetime
from typing import Dict, Any

try:
    from pydantic_settings import BaseSettings
    from pydantic import validator
except ImportError:
    from pydantic import BaseSettings, validator


class TestSettings(BaseSettings):
    """Test configuration settings."""
    
    REDIS_URL: str = "redis://localhost:6379"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    
    class Config:
        env_file = ".env"


def print_header(title: str):
    """Print a formatted test section header."""
    print(f"\n{'='*50}")
    print(f"🧪 {title}")
    print(f"{'='*50}")


def print_success(message: str):
    """Print a success message."""
    print(f"✅ {message}")


def print_error(message: str):
    """Print an error message."""
    print(f"❌ {message}")


def print_info(message: str):
    """Print an info message."""
    print(f"ℹ️  {message}")


def test_basic_connection(client: redis.Redis) -> bool:
    """Test basic Redis connection."""
    print_header("Basic Connection Test")
    
    try:
        # Ping test
        response = client.ping()
        print_success(f"PING response: {response}")
        
        # Basic info
        info = client.info()
        print_info(f"Redis version: {info.get('redis_version', 'unknown')}")
        print_info(f"Uptime: {info.get('uptime_in_seconds', 0)} seconds")
        print_info(f"Connected clients: {info.get('connected_clients', 0)}")
        
        return True
        
    except redis.ConnectionError as e:
        print_error(f"Connection failed: {e}")
        return False
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return False


def test_data_operations(client: redis.Redis) -> bool:
    """Test basic data operations (SET/GET)."""
    print_header("Data Operations Test")
    
    try:
        # String operations
        test_key = "atlas:test:string"
        test_value = f"Hello from Atlas! Timestamp: {datetime.now()}"
        
        client.set(test_key, test_value, ex=60)  # Expires in 60 seconds
        retrieved_value = client.get(test_key).decode('utf-8')
        
        if retrieved_value == test_value:
            print_success(f"SET/GET test passed: {retrieved_value[:50]}...")
        else:
            print_error("SET/GET values don't match")
            return False
            
        # Test expiration
        ttl = client.ttl(test_key)
        print_info(f"Key TTL: {ttl} seconds")
        
        # Hash operations
        hash_key = "atlas:test:hash"
        hash_data = {
            "exchange": "binance",
            "symbol": "BTCUSDT",
            "timestamp": str(int(time.time())),
            "price": "50000.00"
        }
        
        client.hset(hash_key, mapping=hash_data)
        retrieved_hash = client.hgetall(hash_key)
        decoded_hash = {k.decode(): v.decode() for k, v in retrieved_hash.items()}
        
        print_success(f"Hash operations test passed: {len(decoded_hash)} fields")
        print_info(f"Sample hash data: {decoded_hash['exchange']}:{decoded_hash['symbol']}")
        
        # Cleanup
        client.delete(test_key, hash_key)
        
        return True
        
    except Exception as e:
        print_error(f"Data operations failed: {e}")
        return False


def test_rate_limiting(client: redis.Redis) -> bool:
    """Test rate limiting operations (sorted sets)."""
    print_header("Rate Limiting Test")
    
    try:
        # Simulate rate limiting with sorted sets
        rate_limit_key = "rate_limit:test_user"
        current_time = int(time.time())
        window_size = 60  # 60 seconds
        
        # Add multiple requests
        request_times = [current_time - i for i in range(5)]
        for req_time in request_times:
            client.zadd(rate_limit_key, {str(req_time): req_time})
        
        # Count requests in current window
        window_start = current_time - window_size
        count = client.zcount(rate_limit_key, window_start, current_time)
        
        print_success(f"Rate limiting test passed: {count} requests in window")
        
        # Remove old entries (simulate cleanup)
        removed = client.zremrangebyscore(rate_limit_key, 0, window_start)
        print_info(f"Cleaned up {removed} old entries")
        
        # Get current count
        current_count = client.zcard(rate_limit_key)
        print_info(f"Current active requests: {current_count}")
        
        # Cleanup
        client.delete(rate_limit_key)
        
        return True
        
    except Exception as e:
        print_error(f"Rate limiting test failed: {e}")
        return False


def test_job_queues(client: redis.Redis) -> bool:
    """Test job queue operations (lists)."""
    print_header("Job Queue Test")
    
    try:
        # Test Celery-style job queues
        queue_name = "celery:test"
        result_key = "celery-task-meta-test123"
        
        # Simulate job creation
        job_data = {
            "id": "test123",
            "task": "atlas.tasks.data_backfill",
            "args": ["binance", "BTCUSDT", "trades"],
            "kwargs": {"start_date": "2024-01-01", "end_date": "2024-01-02"},
            "retries": 0,
            "eta": None
        }
        
        # Push job to queue
        client.lpush(queue_name, str(job_data))
        queue_length = client.llen(queue_name)
        print_success(f"Job queued successfully. Queue length: {queue_length}")
        
        # Pop job from queue (simulate worker)
        job = client.rpop(queue_name)
        if job:
            print_success(f"Job retrieved: {str(job.decode())[:100]}...")
        else:
            print_error("Failed to retrieve job from queue")
            return False
            
        # Simulate job result storage
        result_data = {
            "status": "SUCCESS",
            "result": {"rows_processed": 1000000, "execution_time": 45.2},
            "traceback": None,
            "children": [],
            "date_done": datetime.now().isoformat()
        }
        
        client.set(result_key, str(result_data), ex=3600)  # Store for 1 hour
        print_success("Job result stored successfully")
        
        # Cleanup
        client.delete(queue_name, result_key)
        
        return True
        
    except Exception as e:
        print_error(f"Job queue test failed: {e}")
        return False


def test_memory_and_performance(client: redis.Redis) -> bool:
    """Test memory usage and performance."""
    print_header("Memory & Performance Test")
    
    try:
        # Get memory info
        memory_info = client.info('memory')
        used_memory = memory_info.get('used_memory_human', 'unknown')
        max_memory = memory_info.get('maxmemory_human', 'unlimited')
        
        print_info(f"Used memory: {used_memory}")
        print_info(f"Max memory: {max_memory}")
        
        # Performance test - batch operations
        start_time = time.time()
        pipe = client.pipeline()
        
        # Batch set operations
        for i in range(1000):
            pipe.set(f"perf:test:{i}", f"value_{i}", ex=10)
        
        pipe.execute()
        set_time = time.time() - start_time
        
        print_success(f"Batch SET performance: 1000 operations in {set_time:.3f}s")
        
        # Batch get operations
        start_time = time.time()
        pipe = client.pipeline()
        
        for i in range(1000):
            pipe.get(f"perf:test:{i}")
            
        results = pipe.execute()
        get_time = time.time() - start_time
        
        print_success(f"Batch GET performance: 1000 operations in {get_time:.3f}s")
        print_info(f"Retrieved {len([r for r in results if r])} values")
        
        # Cleanup performance test keys
        keys_to_delete = [f"perf:test:{i}" for i in range(1000)]
        deleted = client.delete(*keys_to_delete)
        print_info(f"Cleaned up {deleted} test keys")
        
        return True
        
    except Exception as e:
        print_error(f"Memory/performance test failed: {e}")
        return False


def get_redis_summary(client: redis.Redis) -> Dict[str, Any]:
    """Get Redis server summary information."""
    try:
        info = client.info()
        return {
            "version": info.get('redis_version', 'unknown'),
            "mode": info.get('redis_mode', 'unknown'),
            "uptime_days": info.get('uptime_in_days', 0),
            "connected_clients": info.get('connected_clients', 0),
            "used_memory_human": info.get('used_memory_human', 'unknown'),
            "total_commands_processed": info.get('total_commands_processed', 0),
            "keyspace_hits": info.get('keyspace_hits', 0),
            "keyspace_misses": info.get('keyspace_misses', 0),
        }
    except Exception:
        return {}


def main():
    """Main test function."""
    print("🚀 Atlas Data Platform - Redis Connection Test")
    print(f"⏰ Test started at: {datetime.now()}")
    
    # Load settings
    try:
        settings = TestSettings()
        print_info(f"Redis URL: {settings.REDIS_URL}")
    except Exception as e:
        print_error(f"Failed to load settings: {e}")
        sys.exit(1)
    
    # Create Redis client
    try:
        client = redis.from_url(settings.REDIS_URL, decode_responses=False)
    except Exception as e:
        print_error(f"Failed to create Redis client: {e}")
        sys.exit(1)
    
    # Run tests
    test_results = {
        "Basic Connection": test_basic_connection(client),
        "Data Operations": test_data_operations(client),
        "Rate Limiting": test_rate_limiting(client),
        "Job Queues": test_job_queues(client),
        "Memory & Performance": test_memory_and_performance(client),
    }
    
    # Print results summary
    print_header("Test Results Summary")
    
    passed_tests = sum(test_results.values())
    total_tests = len(test_results)
    
    for test_name, passed in test_results.items():
        status = "PASS" if passed else "FAIL"
        emoji = "✅" if passed else "❌"
        print(f"{emoji} {test_name}: {status}")
    
    print(f"\n📊 Overall: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("\n🎉 All tests passed! Redis is ready for Atlas Data Platform.")
        
        # Print Redis summary
        summary = get_redis_summary(client)
        if summary:
            print_header("Redis Server Summary")
            for key, value in summary.items():
                print_info(f"{key.replace('_', ' ').title()}: {value}")
    else:
        print(f"\n⚠️  {total_tests - passed_tests} test(s) failed. Please check Redis configuration.")
        sys.exit(1)


if __name__ == "__main__":
    main()
