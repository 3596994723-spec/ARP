from app.utils.response import success_response, error_response


class TestSuccessResponse:
    def test_default_values(self):
        result = success_response()
        assert result["code"] == 0
        assert result["message"] == "success"
        assert result["data"] is None
        assert "request_id" in result
        assert "timestamp" in result

    def test_with_data(self):
        data = {"key": "value"}
        result = success_response(data=data)
        assert result["data"] == data
        assert result["code"] == 0

    def test_with_custom_message(self):
        result = success_response(message="操作成功")
        assert result["message"] == "操作成功"

    def test_request_id_is_string(self):
        result = success_response()
        assert isinstance(result["request_id"], str)

    def test_timestamp_is_string(self):
        result = success_response()
        assert isinstance(result["timestamp"], str)

    def test_unique_request_id(self):
        r1 = success_response()
        r2 = success_response()
        assert r1["request_id"] != r2["request_id"]

    def test_with_list_data(self):
        data = [1, 2, 3]
        result = success_response(data=data)
        assert result["data"] == data

    def test_with_nested_data(self):
        data = {"a": {"b": [1, 2, 3]}}
        result = success_response(data=data)
        assert result["data"] == data


class TestErrorResponse:
    def test_required_params(self):
        result = error_response(code=400, message="参数错误")
        assert result["code"] == 400
        assert result["message"] == "参数错误"
        assert result["data"] is None
        assert "request_id" in result
        assert "timestamp" in result

    def test_with_data(self):
        data = {"field": "username", "error": "required"}
        result = error_response(code=422, message="验证失败", data=data)
        assert result["data"] == data

    def test_request_id_is_string(self):
        result = error_response(code=500, message="服务器错误")
        assert isinstance(result["request_id"], str)

    def test_timestamp_is_string(self):
        result = error_response(code=500, message="服务器错误")
        assert isinstance(result["timestamp"], str)

    def test_unique_request_id(self):
        r1 = error_response(code=400, message="错误1")
        r2 = error_response(code=400, message="错误2")
        assert r1["request_id"] != r2["request_id"]

    def test_various_error_codes(self):
        for code in [400, 401, 403, 404, 500, 503]:
            result = error_response(code=code, message=f"错误{code}")
            assert result["code"] == code
