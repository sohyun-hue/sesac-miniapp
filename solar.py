from langchain_upstage import ChatUpstage


def chat(messages, model="solar-mini-4-5", *, output_schema=None, **settings):
    """ChatUpstage로 Solar를 호출하고 스키마가 있으면 검증된 객체를 돌려줍니다."""
    settings.setdefault("max_retries", 0)
    client = ChatUpstage(model=model, **settings)
    if output_schema is not None:
        structured_client = client.with_structured_output(
            output_schema, method="json_schema", strict=True
        )
        return structured_client.invoke(messages)

    response = client.invoke(messages)
    # 일반 텍스트 호출은 앱과 테스트가 사용하던 응답 형식을 유지합니다.
    return {"choices": [{"message": {"content": response.text}}]}
