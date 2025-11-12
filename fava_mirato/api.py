"""API 路由处理 - 新架构版本"""

import logging
from flask import Blueprint, request, jsonify

logger = logging.getLogger(__name__)


def create_api_blueprint(extension) -> Blueprint:
    """创建 API Blueprint"""
    api = Blueprint("mirato_api", __name__)

    # ========== 基础数据 API ==========

    @api.route("/accounts")
    def get_accounts():
        """获取账户列表"""
        try:
            accounts = extension.get_accounts()
            return jsonify({"success": True, "data": accounts})
        except Exception as e:
            logger.error(f"Failed to get accounts: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/commodities")
    def get_commodities():
        """获取商品列表"""
        try:
            commodities = extension.get_commodities()
            return jsonify({"success": True, "data": commodities})
        except Exception as e:
            logger.error(f"Failed to get commodities: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/query", methods=["POST"])
    def execute_query():
        """执行 BQL 查询"""
        try:
            data = request.get_json()
            bql_query = data.get("query", "")

            if not bql_query:
                return jsonify({"success": False, "error": "查询不能为空"}), 400

            result = extension.execute_bql(bql_query)
            return jsonify(result)
        except Exception as e:
            logger.error(f"Query execution failed: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/variables")
    def get_variables():
        """获取模板变量"""
        try:
            variables = extension.get_template_variables()
            return jsonify({"success": True, "data": variables})
        except Exception as e:
            logger.error(f"Failed to get variables: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    # ========== 模板市场 API ==========

    @api.route("/templates/list")
    def list_templates():
        """列出所有模板"""
        try:
            # 获取过滤参数
            filters = {}
            if request.args.get("installed"):
                filters["installed"] = request.args.get("installed") == "true"
            if request.args.get("tags"):
                filters["tags"] = request.args.get("tags").split(",")
            if request.args.get("source"):
                filters["source"] = request.args.get("source")

            templates = extension.template_registry.list_all(filters)

            # 转换为 JSON 可序列化格式
            templates_data = [t.to_dict() for t in templates]

            return jsonify({"success": True, "data": templates_data})
        except Exception as e:
            logger.error(f"Failed to list templates: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/templates/search")
    def search_templates():
        """搜索模板"""
        try:
            query = request.args.get("q", "")
            if not query:
                return jsonify({"success": False, "error": "搜索关键词不能为空"}), 400

            results = extension.template_registry.search(query)
            results_data = [t.to_dict() for t in results]

            return jsonify({"success": True, "data": results_data})
        except Exception as e:
            logger.error(f"Template search failed: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/templates/<template_id>")
    def get_template(template_id: str):
        """获取模板详情"""
        try:
            metadata = extension.template_registry.get_template(template_id)
            if not metadata:
                return jsonify({"success": False, "error": "模板不存在"}), 404

            return jsonify({"success": True, "data": metadata.to_dict()})
        except Exception as e:
            logger.error(f"Failed to get template {template_id}: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/templates/<template_id>/dependencies")
    def check_template_dependencies(template_id: str):
        """检查模板依赖"""
        try:
            metadata = extension.template_registry.get_template(template_id)
            if not metadata:
                return jsonify({"success": False, "error": "模板不存在"}), 404

            deps_result = extension.dependency_manager.check(metadata)

            return jsonify({"success": True, "data": deps_result.to_dict()})
        except Exception as e:
            logger.error(
                f"Failed to check dependencies for {template_id}: {e}", exc_info=True
            )
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/templates/install", methods=["POST"])
    def install_template():
        """安装模板"""
        try:
            data = request.get_json()
            template_id = data.get("template_id")

            if not template_id:
                return jsonify({"success": False, "error": "模板ID不能为空"}), 400

            success = extension.template_registry.install_template(template_id)

            if success:
                return jsonify(
                    {"success": True, "message": f"模板 {template_id} 安装成功"}
                )
            else:
                return jsonify({"success": False, "error": "模板安装失败"}), 500

        except Exception as e:
            logger.error(f"Failed to install template: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/templates/uninstall", methods=["POST"])
    def uninstall_template():
        """卸载模板"""
        try:
            data = request.get_json()
            template_id = data.get("template_id")

            if not template_id:
                return jsonify({"success": False, "error": "模板ID不能为空"}), 400

            success = extension.template_registry.uninstall_template(template_id)

            if success:
                return jsonify(
                    {"success": True, "message": f"模板 {template_id} 卸载成功"}
                )
            else:
                return jsonify({"success": False, "error": "模板卸载失败"}), 500

        except Exception as e:
            logger.error(f"Failed to uninstall template: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/templates/sync", methods=["POST"])
    def sync_templates():
        """同步远程模板"""
        try:
            data = request.get_json() or {}
            repo_url = data.get("repo_url")

            templates = extension.template_registry.sync_remote(repo_url)
            templates_data = [t.to_dict() for t in templates]

            return jsonify(
                {
                    "success": True,
                    "message": f"同步了 {len(templates)} 个模板",
                    "data": templates_data,
                }
            )
        except Exception as e:
            logger.error(f"Failed to sync templates: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/templates/check-updates")
    def check_updates():
        """检查模板更新"""
        try:
            updates = extension.template_registry.check_updates()

            return jsonify({"success": True, "data": updates})
        except Exception as e:
            logger.error(f"Failed to check updates: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    # ========== 交互式模板 API ==========

    @api.route("/templates/<template_id>/execute", methods=["POST"])
    async def execute_template(template_id: str):
        """执行交互式模板"""
        try:
            # 获取模板
            metadata = extension.template_registry.get_template(template_id)
            if not metadata:
                return jsonify({"success": False, "error": "模板不存在"}), 404

            # 检查依赖
            deps_result = extension.dependency_manager.check(metadata)
            if not deps_result.all_satisfied:
                return (
                    jsonify(
                        {
                            "success": False,
                            "error": "模板依赖未满足",
                            "dependencies": deps_result.to_dict(),
                        }
                    ),
                    400,
                )

            # 加载模板
            loaded = extension.template_loader.load(template_id, metadata)
            if not loaded or not loaded.handler:
                return (
                    jsonify({"success": False, "error": "模板加载失败或没有 handler"}),
                    500,
                )

            # 获取用户输入
            user_input = request.get_json() or {}

            # 执行 handler
            result = await loaded.handler.handle_request(
                user_input, extension.template_context
            )

            return jsonify({"success": True, "data": result})

        except Exception as e:
            logger.error(
                f"Failed to execute template {template_id}: {e}", exc_info=True
            )
            return jsonify({"success": False, "error": str(e)}), 500

    # ========== Ollama API（向后兼容）==========

    @api.route("/ollama/available")
    def check_ollama():
        """检查 Ollama 是否可用"""
        try:
            # 简单的 HTTP 检查
            import requests

            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            available = response.status_code == 200

            return jsonify({"success": True, "available": available})
        except Exception:
            return jsonify({"success": True, "available": False})

    @api.route("/ollama/optimize", methods=["POST"])
    def optimize_query():
        """AI 优化查询（向后兼容）"""
        try:
            from fava_mirato.ollama_client import OllamaClient

            ollama_client = OllamaClient()

            if not ollama_client.is_available():
                return (
                    jsonify({"success": False, "error": "Ollama 服务不可用"}),
                    503,
                )

            data = request.get_json()
            bql_query = data.get("query", "")
            query_result = data.get("result")

            result = ollama_client.suggest_query_optimization(bql_query, query_result)
            return jsonify(result)
        except Exception as e:
            logger.error(f"Query optimization failed: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/ollama/describe", methods=["POST"])
    def describe_report():
        """AI 生成报表描述（向后兼容）"""
        try:
            from fava_mirato.ollama_client import OllamaClient

            ollama_client = OllamaClient()

            if not ollama_client.is_available():
                return (
                    jsonify({"success": False, "error": "Ollama 服务不可用"}),
                    503,
                )

            data = request.get_json()
            query_result = data.get("result", {})
            chart_type = data.get("chart_type")

            result = ollama_client.generate_report_description(
                query_result, chart_type
            )
            return jsonify(result)
        except Exception as e:
            logger.error(f"Report description failed: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    @api.route("/ollama/suggest-chart", methods=["POST"])
    def suggest_chart():
        """AI 建议图表类型（向后兼容）"""
        try:
            from fava_mirato.ollama_client import OllamaClient

            ollama_client = OllamaClient()

            if not ollama_client.is_available():
                return (
                    jsonify({"success": False, "error": "Ollama 服务不可用"}),
                    503,
                )

            data = request.get_json()
            query_result = data.get("result", {})

            result = ollama_client.suggest_chart_type(query_result)
            return jsonify(result)
        except Exception as e:
            logger.error(f"Chart suggestion failed: {e}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500

    return api
