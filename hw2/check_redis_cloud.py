"""Check the Redis Cloud connection without writing sensor samples."""

from redis.exceptions import RedisError

from redis_config import create_redis_client


def main():
    try:
        with create_redis_client() as client:
            print(f"Redis PING: {client.ping()}")
    except (RedisError, RuntimeError, ValueError) as error:
        raise SystemExit(f"Redis connection failed: {error}") from error


if __name__ == "__main__":
    main()
