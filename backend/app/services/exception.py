from fastapi import HTTPException
from loguru import logger


def throw_http_exception(status_code: int, detail: str, **kwargs):
    logger.error(detail)
    raise HTTPException(status_code, detail=detail, **kwargs)



def dict_get_throw(data: dict[any, any], key: str):
    if not isinstance(data, dict):
        throw_http_exception(400, f"No key named { key }  in non-dict data")

    if  key not in data:
        throw_http_exception(400, f"No key named { key }  in data with keys: {data.keys()}")
    return data[key]
