from redis.asyncio import Redis

from app.core.config import settings
from fastapi import HTTPException, Request, status


def create_redis_client() -> Redis:

    return Redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
        health_check_interval=30,
    )


async def close_redis_client(redis_client: Redis) -> None:

    await redis_client.aclose()


async def enforce_auth_rate_limit(
    request: Request,
    account: str | None = None,
) -> None:
    redis_client = create_redis_client()
    client_ip = request.client.host if request.client else "unknown"
    keys = [
        f"jobpulse:auth-rate:ip:{client_ip}",
    ]
    if account:
        normalized = account.strip().lower()
        keys.append(f"jobpulse:auth-rate:account:{normalized}")
    try:
        for key in keys:
            count = await redis_client.incr(key)
            if count == 1:
                await redis_client.expire(key, 60)
            if count > settings.AUTH_RATE_LIMIT_PER_MINUTE:
                raise HTTPException(
                    status.HTTP_429_TOO_MANY_REQUESTS,
                    "Too many authentication attempts",
                )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Rate limiter is unavailable",
        ) from exc
    finally:
        await close_redis_client(redis_client)