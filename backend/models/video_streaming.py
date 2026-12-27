from fastapi_camelcase import CamelModel


class SignedUrlResponse(CamelModel):
    """署名付きURL レスポンス"""

    url: str
    expires_in_minutes: int


class HlsStreamResponse(CamelModel):
    """HLSストリーミング レスポンス（署名パラメータ付き）"""

    url: str
    expires_in_minutes: int
    signing_query_string: str


class LocalStreamSessionResponse(CamelModel):
    """ローカル動画ストリーミングセッション レスポンス"""

    url: str
    expires_in_minutes: int
