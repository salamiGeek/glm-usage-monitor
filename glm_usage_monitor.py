#!/usr/bin/env python3
"""
GLM API 使用量监控插件
支持微信扫码登录，自动保存 cookies
"""

import json
import time
import argparse
from datetime import datetime
from playwright.sync_api import sync_playwright

class GLMApiUsageMonitor:
    def __init__(self, cookies_file='glm_cookies.json'):
        self.cookies_file = cookies_file
        self.usage_url = 'https://bigmodel.cn/usercenter/glm-coding/usage'
        
    def login_and_get_usage(self, headless=False):
        """首次使用，需要微信扫码登录"""
        print("=" * 60)
        print("🚀 首次使用，需要微信扫码登录")
        print("=" * 60)
        
        with sync_playwright() as p:
            # 启动浏览器（非无头模式，显示窗口）
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context()
            page = context.new_page()
            
            try:
                # 访问使用量页面
                page.goto(self.usage_url)
                print("📱 请在打开的浏览器中使用微信扫码登录...")
                print("✅ 登录成功后，插件将自动获取使用量数据")
                
                # 等待跳转到使用量页面（最长等待5分钟）
                try:
                    page.wait_for_url('**/glm-coding/usage', timeout=300000)
                    print("✅ 登录成功！正在获取使用量数据...")
                    time.sleep(3)  # 等待页面完全加载
                    
                except Exception as e:
                    print(f"⚠️  等待跳转超时: {e}")
                    print("📝 请确认是否已登录成功")
                    browser.close()
                    return None
                
                # 获取使用量数据
                usage_data = self._extract_usage_data(page)
                
                # 保存 cookies
                cookies = context.cookies()
                with open(self.cookies_file, 'w', encoding='utf-8') as f:
                    json.dump(cookies, f, ensure_ascii=False, indent=2)
                print(f"✅ Cookies 已保存到 {self.cookies_file}")
                print("💡 下次运行将自动使用保存的登录信息")
                
                browser.close()
                return usage_data
                
            except Exception as e:
                print(f"❌ 发生错误: {e}")
                browser.close()
                return None
    
    def get_usage_auto(self, headless=True):
        """使用保存的 cookies 自动获取使用量"""
        try:
            with open(self.cookies_file, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
        except FileNotFoundError:
            print(f"❌ 未找到 cookies 文件: {self.cookies_file}")
            print("💡 请首次运行时使用 --login 参数")
            return None
        
        with sync_playwright() as p:
            # 启动浏览器
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context()
            context.add_cookies(cookies)
            page = context.new_page()
            
            try:
                print("🔄 正在获取使用量数据...")
                page.goto(self.usage_url)
                
                # 等待页面加载
                page.wait_for_load_state('networkidle', timeout=10000)
                time.sleep(2)
                
                # 获取使用量数据
                usage_data = self._extract_usage_data(page)
                
                browser.close()
                return usage_data
                
            except Exception as e:
                print(f"❌ 获取数据失败: {e}")
                browser.close()
                return None
    
    def _extract_usage_data(self, page):
        """提取使用量数据"""
        data = page.evaluate('''
            () => {
                const text = document.body.innerText;
                
                // 解析数据
                const result = {
                    timestamp: new Date().toISOString(),
                    raw_data: text
                };
                
                // 提取每5小时使用限额
                const fiveHourMatch = text.match(/每5小时使用限额\\s*(\\d+)\\s*%\\s*已使用\\s*重置时间：([^\\n]+)/);
                if (fiveHourMatch) {
                    result.five_hour = {
                        percent: fiveHourMatch[1],
                        reset_time: fiveHourMatch[2].trim()
                    };
                }
                
                // 提取MCP每月额度
                const mcpMatch = text.match(/MCP每月额度\\s*(\\d+)\\s*%\\s*已使用\\s*(\\d+\\s*\\/\\s*\\d+\\s*次)\\s*重置时间：([^\\n]+)/);
                if (mcpMatch) {
                    result.mcp_monthly = {
                        percent: mcpMatch[1],
                        usage: mcpMatch[2],
                        reset_time: mcpMatch[3].trim()
                    };
                }
                
                // 提取TOKENS总量
                const tokensMatch = text.match(/TOKENS总量\\s*([\\d,]+)/);
                if (tokensMatch) {
                    result.tokens = tokensMatch[1];
                }
                
                // 提取更新时间
                const updateMatch = text.match(/最近更新时间：([^\\n]+)/);
                if (updateMatch) {
                    result.update_time = updateMatch[1].trim();
                }
                
                return result;
            }
        ''')
        
        return data
    
    def format_output(self, usage_data):
        """格式化输出使用量数据"""
        if not usage_data:
            print("❌ 没有获取到数据")
            return
        
        print("\n" + "=" * 60)
        print("📊 GLM API 使用量统计")
        print("=" * 60)
        print(f"🕐 获取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📅 数据更新: {usage_data.get('update_time', '未知')}")
        print("-" * 60)
        
        # 每5小时使用限额
        if 'five_hour' in usage_data:
            fh = usage_data['five_hour']
            print(f"⏱️  每5小时使用限额:")
            print(f"   已使用: {fh['percent']}%")
            print(f"   重置时间: {fh['reset_time']}")
            print()
        
        # MCP每月额度
        if 'mcp_monthly' in usage_data:
            mcp = usage_data['mcp_monthly']
            print(f"📦 MCP每月额度:")
            print(f"   已使用: {mcp['percent']}% ({mcp['usage']})")
            print(f"   重置时间: {mcp['reset_time']}")
            print()
        
        # TOKENS总量
        if 'tokens' in usage_data:
            print(f"🔢 TOKENS总量: {usage_data['tokens']}")
            print()
        
        print("=" * 60)
        print("💡 提示: 数据非实时，约延迟1小时")
        print("=" * 60)
        
        # 返回结构化数据
        return usage_data
    
    def save_to_file(self, usage_data, filename='usage_data.json'):
        """保存数据到文件"""
        if usage_data:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(usage_data, f, ensure_ascii=False, indent=2)
            print(f"✅ 数据已保存到 {filename}")


def main():
    parser = argparse.ArgumentParser(
        description='GLM API 使用量监控插件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  首次使用（需要登录）:
    python glm_usage_monitor.py --login
  
  自动获取使用量:
    python glm_usage_monitor.py
  
  显示浏览器窗口（调试用）:
    python glm_usage_monitor.py --no-headless
  
  保存数据到文件:
    python glm_usage_monitor.py --save
        """
    )
    
    parser.add_argument('--login', action='store_true', 
                       help='首次使用，需要微信扫码登录')
    parser.add_argument('--no-headless', action='store_true',
                       help='显示浏览器窗口（默认无头模式）')
    parser.add_argument('--save', action='store_true',
                       help='保存数据到文件')
    parser.add_argument('--output', type=str, default='usage_data.json',
                       help='输出文件名（默认: usage_data.json）')
    
    args = parser.parse_args()
    
    monitor = GLMApiUsageMonitor()
    
    # 首次登录或自动获取
    if args.login:
        usage_data = monitor.login_and_get_usage(headless=False)
    else:
        usage_data = monitor.get_usage_auto(headless=not args.no_headless)
    
    # 格式化输出
    if usage_data:
        result = monitor.format_output(usage_data)
        
        # 保存到文件
        if args.save:
            monitor.save_to_file(result, args.output)
        
        return result
    else:
        return None


if __name__ == '__main__':
    main()
