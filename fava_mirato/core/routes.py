"""Fava Mirato API 路由模块"""

import logging
from typing import Dict, Any, List
from flask import request, jsonify, current_app
from fava.ext import FavaExtensionBase

logger = logging.getLogger(__name__)

# 全局变量：存储扩展实例，用于路由处理
_extension_instance: FavaExtensionBase = None

# 全局变量：存储模板路由（用于延迟注册）
_template_routes: Dict[str, Any] = {}


def register_routes(extension: FavaExtensionBase):
    """
    注册 API 路由到 Flask 应用
    
    注意：Flask 2.2+ 不允许在处理第一个请求后注册路由。
    我们使用延迟注册机制：先存储扩展实例，然后在第一次请求时注册路由。
    
    Args:
        extension: MiratoExtension 实例
    """
    global _extension_instance
    _extension_instance = extension
    
    # 检查是否在应用上下文中
    try:
        app = current_app._get_current_object()
    except RuntimeError:
        logger.error("Not in Flask application context, cannot register routes")
        return
    
    # 检查路由是否已经注册（避免重复注册）
    existing_rules = [str(rule) for rule in app.url_map.iter_rules()]
    if any('/mirato/api/templates/install' in str(rule) for rule in existing_rules):
        logger.info("Mirato API routes already registered, skipping...")
        return
    
    # 尝试立即注册路由
    # 函数定义在 _do_register_routes 和 _setup_delayed_registration 中
    _try_register_routes(app, extension)


def _try_register_routes(app, extension):
    """尝试注册路由，如果失败则设置延迟注册"""
    try:
        # 检查应用是否已经处理了第一个请求
        if hasattr(app, '_got_first_request') and app._got_first_request:
            logger.warning("⚠️  Application has already handled first request, using delayed registration")
            # 使用 404 处理器来延迟注册
            _setup_delayed_registration(app, extension)
            return
        
        # 立即注册所有路由
        _do_register_routes(app, extension)
        
    except AssertionError as e:
        # Flask 2.2+ 的限制：不能在处理第一个请求后注册路由
        logger.warning(f"⚠️  Cannot register routes now (Flask 2.2+ restriction): {e}")
        logger.warning("⚠️  Using delayed registration mechanism")
        _setup_delayed_registration(app, extension)
    except Exception as e:
        logger.error(f"❌ Failed to register routes: {e}", exc_info=True)


def _do_register_routes(app):
    """实际注册路由的函数"""
    # 注册所有路由
    app.add_url_rule('/mirato/api/templates/install', 'mirato_install_template', install_template, methods=['POST'])
    app.add_url_rule('/mirato/api/templates/uninstall', 'mirato_uninstall_template', uninstall_template, methods=['POST'])
    app.add_url_rule('/mirato/api/templates/sync', 'mirato_sync_templates', sync_templates, methods=['POST'])
    app.add_url_rule('/mirato/api/config/quick-access-order', 'mirato_save_quick_access_order', save_quick_access_order, methods=['POST'])
    app.add_url_rule('/mirato/api/config/quick-access-order', 'mirato_get_quick_access_order', get_quick_access_order, methods=['GET'])
    
    logger.info(f"✅ Fava Mirato API routes registered at /mirato/api")
    
    # 验证路由是否真的注册成功
    all_routes = [str(rule) for rule in app.url_map.iter_rules()]
    mirato_routes = [r for r in all_routes if 'mirato' in r.lower()]
    
    if mirato_routes:
        logger.info(f"✅ Mirato-related routes found: {mirato_routes}")
    else:
        logger.error("❌ No mirato routes found after registration!")
        logger.error(f"Available routes (first 30): {all_routes[:30]}")


def _setup_delayed_registration(app, extension):
    """设置延迟注册机制：使用 404 错误处理器来手动路由"""
    # 由于 Flask 2.2+ 的限制，我们无法在处理第一个请求后注册路由
    # 所以使用 404 错误处理器来拦截我们的 API 请求并手动处理
    
    # 定义路由处理函数（需要在这里定义，因为它们需要访问 extension）
    def install_template():
        """安装模板"""
        try:
            data = request.get_json()
            template_id = data.get('template_id')
            
            if not template_id:
                return jsonify({
                    'success': False,
                    'error': '缺少 template_id 参数'
                }), 400
            
            # 从 Flask g 对象获取扩展实例（如果可用）
            from flask import g
            ext = getattr(g, 'mirato_extension', extension)
            
            if not ext or not ext.template_registry:
                return jsonify({
                    'success': False,
                    'error': '扩展未初始化'
                }), 500
            
            result = ext.template_registry.install_template(template_id)
            
            if result.get('success'):
                return jsonify({
                    'success': True,
                    'data': result
                })
            else:
                return jsonify({
                    'success': False,
                    'error': result.get('error', '安装失败')
                }), 500
                
        except Exception as e:
            logger.error(f"安装模板失败: {e}", exc_info=True)
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    def uninstall_template():
        """卸载模板"""
        try:
            data = request.get_json()
            template_id = data.get('template_id')
            
            if not template_id:
                return jsonify({
                    'success': False,
                    'error': '缺少 template_id 参数'
                }), 400
            
            # 从 Flask g 对象获取扩展实例（如果可用）
            from flask import g
            ext = getattr(g, 'mirato_extension', extension)
            
            if not ext or not ext.template_registry:
                return jsonify({
                    'success': False,
                    'error': '扩展未初始化'
                }), 500
            
            result = ext.template_registry.uninstall_template(template_id)
            
            if result.get('success'):
                return jsonify({
                    'success': True,
                    'data': result
                })
            else:
                return jsonify({
                    'success': False,
                    'error': result.get('error', '卸载失败')
                }), 500
                
        except Exception as e:
            logger.error(f"卸载模板失败: {e}", exc_info=True)
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    def sync_templates():
        """同步远程模板"""
        try:
            # 从 Flask g 对象获取扩展实例（如果可用）
            from flask import g
            ext = getattr(g, 'mirato_extension', extension)
            
            if not ext or not ext.template_registry:
                return jsonify({
                    'success': False,
                    'error': '扩展未初始化'
                }), 500
            
            synced = ext.template_registry.sync_remote()
            
            if not isinstance(synced, list):
                synced = []
            
            return jsonify({
                'success': True,
                'data': {
                    'synced_count': len(synced),
                    'templates': synced
                }
            })
                
        except Exception as e:
            logger.error(f"同步模板失败: {e}", exc_info=True)
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    def save_quick_access_order():
        """保存快捷访问排序"""
        try:
            data = request.get_json()
            order = data.get('order', [])
            
            if not isinstance(order, list):
                return jsonify({
                    'success': False,
                    'error': 'order 必须是数组'
                }), 400
            
            # 从 Flask g 对象获取扩展实例（如果可用）
            from flask import g
            ext = getattr(g, 'mirato_extension', extension)
            
            if not ext or not ext.config:
                return jsonify({
                    'success': False,
                    'error': '扩展或配置管理器未初始化'
                }), 500
            
            ext.config.set_setting('quick_access_order', order)
            ext.config.save()
            
            return jsonify({
                'success': True,
                'data': {
                    'order': order
                }
            })
                
        except Exception as e:
            logger.error(f"保存快捷访问排序失败: {e}", exc_info=True)
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    def get_quick_access_order():
        """获取快捷访问排序"""
        try:
            # 从 Flask g 对象获取扩展实例（如果可用）
            from flask import g
            ext = getattr(g, 'mirato_extension', extension)
            
            if not ext or not ext.config:
                return jsonify({
                    'success': False,
                    'error': '扩展或配置管理器未初始化'
                }), 500
            
            order = ext.config.get_setting('quick_access_order', [])
            
            return jsonify({
                'success': True,
                'data': {
                    'order': order
                }
            })
                
        except Exception as e:
            logger.error(f"获取快捷访问排序失败: {e}", exc_info=True)
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    # 定义路由映射
    _api_routes = {
        '/mirato/api/templates/install': (install_template, ['POST']),
        '/mirato/api/templates/uninstall': (uninstall_template, ['POST']),
        '/mirato/api/templates/sync': (sync_templates, ['POST']),
        '/mirato/api/config/quick-access-order': (save_quick_access_order, ['POST'], get_quick_access_order, ['GET']),
    }
    
    # 保存原始的 404 处理器
    original_404_handler = None
    try:
        if hasattr(app, 'error_handler_spec'):
            if None in app.error_handler_spec:
                handler_dict = app.error_handler_spec[None]
                # Flask 2.2+ 可能使用不同的结构
                if isinstance(handler_dict, dict) and 404 in handler_dict:
                    original_404_handler = handler_dict[404]
                elif callable(handler_dict):
                    # 如果整个 handler_dict 是一个函数（旧版本 Flask）
                    original_404_handler = handler_dict
    except Exception:
        pass  # 如果无法获取原始处理器，继续
    
    def handle_404(e):
        """拦截 404 请求，如果是我们的 API 路由则手动处理"""
        from flask import request as flask_request
        
        path = flask_request.path
        method = flask_request.method
        
        # 检查是否是模板路由
        if path in _template_routes:
            route_info = _template_routes[path]
            if method in route_info['methods']:
                try:
                    from flask import g
                    g.mirato_extension = route_info['extension']
                    g.template_id = route_info['template_id']
                    return route_info['handler']()
                except Exception as ex:
                    logger.error(f"Error handling template route {path}: {ex}", exc_info=True)
                    return jsonify({'success': False, 'error': str(ex)}), 500
        
        # 检查是否是我们的 API 路由
        if path in _api_routes:
            route_info = _api_routes[path]
            
            # 处理单个处理函数的情况
            if len(route_info) == 2:
                handler, allowed_methods = route_info
                if method in allowed_methods:
                    try:
                        return handler()
                    except Exception as ex:
                        logger.error(f"Error handling {path}: {ex}", exc_info=True)
                        return jsonify({'success': False, 'error': str(ex)}), 500
            
            # 处理多个处理函数的情况（同一个路径，不同方法）
            elif len(route_info) == 4:
                post_handler, post_methods, get_handler, get_methods = route_info
                if method in post_methods:
                    try:
                        return post_handler()
                    except Exception as ex:
                        logger.error(f"Error handling {path} (POST): {ex}", exc_info=True)
                        return jsonify({'success': False, 'error': str(ex)}), 500
                elif method in get_methods:
                    try:
                        return get_handler()
                    except Exception as ex:
                        logger.error(f"Error handling {path} (GET): {ex}", exc_info=True)
                        return jsonify({'success': False, 'error': str(ex)}), 500
        
        # 如果不是我们的路由，调用原始的 404 处理器
        if original_404_handler:
            return original_404_handler(e)
        return jsonify({'error': 'Not found'}), 404
    
    # 使用 WSGI 中间件来拦截请求，绕过 Flask 2.2+ 的限制
    # 这是最可靠的方法，因为它不依赖于 Flask 的内部结构
    try:
        # 保存原始的 WSGI 应用和扩展实例（用于闭包）
        original_wsgi_app = app.wsgi_app
        extension_ref = extension  # 保存扩展引用，供中间件使用
        
        def mirato_wsgi_middleware(environ, start_response):
            """WSGI 中间件：拦截我们的 API 请求"""
            path = environ.get('PATH_INFO', '')
            method = environ.get('REQUEST_METHOD', '')
            
            # 检查是否是模板路由
            if path in _template_routes:
                route_info = _template_routes[path]
                if method in route_info['methods']:
                    try:
                        with app.request_context(environ):
                            from flask import g, request as flask_request
                            g.mirato_extension = route_info['extension']
                            g.template_id = route_info['template_id']
                            # 调用原始handler（它会在内部使用g对象）
                            handler_func = route_info['handler']
                            if callable(handler_func):
                                response = handler_func()
                                # 确保response是Flask Response对象
                                if hasattr(response, '__call__'):
                                    return response(environ, start_response)
                                else:
                                    # 如果不是Response对象，尝试转换为Response
                                    from flask import make_response
                                    resp = make_response(response)
                                    return resp(environ, start_response)
                            else:
                                raise ValueError(f"Handler for {path} is not callable: {type(handler_func)}")
                    except Exception as ex:
                        logger.error(f"Error handling template route {path}: {ex}", exc_info=True)
                        import traceback
                        error_trace = traceback.format_exc()
                        logger.error(f"Full traceback: {error_trace}")
                        error_response = jsonify({
                            'success': False, 
                            'error': str(ex),
                            'traceback': error_trace if logger.level <= logging.DEBUG else None
                        })
                        return error_response(environ, start_response)
            
            # 检查是否是我们的 API 路由
            if path in _api_routes:
                route_info = _api_routes[path]
                
                # 处理单个处理函数的情况
                if len(route_info) == 2:
                    handler, allowed_methods = route_info
                    if method in allowed_methods:
                        try:
                            # 创建 Flask 请求上下文
                            with app.request_context(environ):
                                # 确保扩展实例在上下文中可用
                                from flask import g
                                g.mirato_extension = extension_ref
                                response = handler()
                                # 将 Flask Response 转换为 WSGI 响应
                                return response(environ, start_response)
                        except Exception as ex:
                            logger.error(f"Error handling {path}: {ex}", exc_info=True)
                            error_response = jsonify({'success': False, 'error': str(ex)})
                            return error_response(environ, start_response)
                
                # 处理多个处理函数的情况（同一个路径，不同方法）
                elif len(route_info) == 4:
                    post_handler, post_methods, get_handler, get_methods = route_info
                    if method in post_methods:
                        try:
                            with app.request_context(environ):
                                from flask import g
                                g.mirato_extension = extension_ref
                                response = post_handler()
                                return response(environ, start_response)
                        except Exception as ex:
                            logger.error(f"Error handling {path} (POST): {ex}", exc_info=True)
                            error_response = jsonify({'success': False, 'error': str(ex)})
                            return error_response(environ, start_response)
                    elif method in get_methods:
                        try:
                            with app.request_context(environ):
                                from flask import g
                                g.mirato_extension = extension_ref
                                response = get_handler()
                                return response(environ, start_response)
                        except Exception as ex:
                            logger.error(f"Error handling {path} (GET): {ex}", exc_info=True)
                            error_response = jsonify({'success': False, 'error': str(ex)})
                            return error_response(environ, start_response)
            
            # 如果不是我们的路由，调用原始的 WSGI 应用
            return original_wsgi_app(environ, start_response)
        
        # 替换 WSGI 应用
        app.wsgi_app = mirato_wsgi_middleware
        
        logger.info(f"✅ Fava Mirato API routes registered via WSGI middleware at /mirato/api")
    except Exception as e:
        logger.error(f"Failed to register WSGI middleware: {e}", exc_info=True)
        import traceback
        traceback.print_exc()


def _register_template_route(app, path: str, handler, methods: List[str], template_id: str, extension: FavaExtensionBase):
    """
    注册模板路由
    
    Args:
        app: Flask应用实例
        path: 完整路由路径
        handler: 路由处理函数
        methods: HTTP方法列表
        template_id: 模板ID
        extension: MiratoExtension实例
    """
    # 保存handler和extension的引用（用于闭包）
    handler_ref = handler
    extension_ref = extension
    template_id_ref = template_id
    
    def wrapped_handler():
        """包装handler，确保可以访问extension和template_context"""
        from flask import g
        # 将extension存储到g对象中，供handler使用
        g.mirato_extension = extension_ref
        g.template_id = template_id_ref
        try:
            return handler_ref()
        except Exception as e:
            logger.error(f"Template route handler failed for {path}: {e}", exc_info=True)
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    # 同时添加到全局模板路由字典（用于延迟注册）
    _template_routes[path] = {
        'handler': handler_ref,  # 原始handler
        'wrapped_handler': wrapped_handler,  # 包装后的handler（用于直接注册）
        'methods': methods,
        'template_id': template_id_ref,
        'extension': extension_ref
    }
    
    try:
        route_name = f'mirato_template_{template_id_ref}_{path.replace("/", "_").replace("-", "_")}'
        app.add_url_rule(path, route_name, wrapped_handler, methods=methods)
        logger.info(f"Registered template route: {path} for template {template_id_ref}")
    except Exception as e:
        logger.warning(f"Cannot register template route {path} directly (will use delayed registration): {e}")
        # 不抛出异常，使用延迟注册


def _add_template_route_to_delayed_registry(app, path: str, handler, methods: List[str], template_id: str, extension: FavaExtensionBase):
    """将模板路由添加到延迟注册字典"""
    # 保存引用（用于闭包）
    handler_ref = handler
    extension_ref = extension
    template_id_ref = template_id
    
    def wrapped_handler():
        """包装handler，确保可以访问extension和template_context"""
        from flask import g
        g.mirato_extension = extension_ref
        g.template_id = template_id_ref
        try:
            return handler_ref()
        except Exception as e:
            logger.error(f"Template route handler failed for {path}: {e}", exc_info=True)
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    _template_routes[path] = {
        'handler': handler_ref,  # 原始handler
        'wrapped_handler': wrapped_handler,  # 包装后的handler
        'methods': methods,
        'template_id': template_id_ref,
        'extension': extension_ref
    }
    logger.info(f"Added template route to delayed registry: {path} for template {template_id_ref}")


def _get_extension() -> FavaExtensionBase:
    """从 Flask 应用上下文中获取 MiratoExtension 实例"""
    try:
        # 方法1: 从 g.ledger.extensions 获取（Fava 的标准方式）
        from flask import g
        if hasattr(g, 'ledger') and hasattr(g.ledger, 'extensions'):
            for ext in g.ledger.extensions:
                if hasattr(ext, 'name') and ext.name == 'mirato':
                    return ext
        
        # 方法2: 从应用的扩展字典中获取
        extensions = getattr(current_app, 'extensions', {})
        
        # 尝试多种方式查找扩展
        if 'fava' in extensions:
            fava_ext = extensions['fava']
            if hasattr(fava_ext, 'extensions'):
                for ext in fava_ext.extensions:
                    if hasattr(ext, 'name') and ext.name == 'mirato':
                        return ext
        
        # 方法3: 直接从 extensions 获取
        if 'mirato' in extensions:
            return extensions['mirato']
        
        # 方法4: 从 current_app.config 获取（如果存储了扩展引用）
        if hasattr(current_app, 'config'):
            mirato_ext = current_app.config.get('FAVA_MIRATO_EXTENSION')
            if mirato_ext:
                return mirato_ext
        
        logger.warning("无法找到 MiratoExtension 实例")
        return None
    except Exception as e:
        logger.error(f"获取扩展实例失败: {e}", exc_info=True)
        return None

