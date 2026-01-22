#!/usr/bin/env python3
"""
API使用量监控插件
支持GLM和MiniMax平台
遵循SOLID原则设计
"""

import json
import os
import re
import argparse
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any


class Platform(Enum):
    GLM = "glm"
    MINIMAX = "minimax"


class UsageMonitor(ABC):
    """抽象基类，定义统一接口"""
    
    @abstractmethod
    def get_usage(self, headless: bool = True) -> Optional[Dict[str, Any]]:
        pass
    
    @abstractmethod
    def format_output(self, usage_data: Dict[str, Any]) -> None:
        pass
    
    @abstractmethod
    def save_to_file(self, usage_data: Dict[str, Any], filename: str) -> None:
        pass
    
    @abstractmethod
    def clear_auth_state(self) -> None:
        pass


class MiniMaxMonitor(UsageMonitor):
    def __init__(self, context_file: str = "./minimax_auth_state.json"):
        self.context_file = context_file
        self.url = "https://platform.minimaxi.com/user-center/payment/coding-plan"
        
        context_dir = os.path.dirname(self.context_file)
        if context_dir and not os.path.exists(context_dir):
            os.makedirs(context_dir)
    
    def get_usage(self, headless: bool = True) -> Optional[Dict[str, Any]]:
        from playwright.async_api import async_playwright
        import asyncio
        
        async def _get_usage():
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=headless,
                    args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
                )
                
                storage_state = None
                if os.path.exists(self.context_file):
                    try:
                        storage_state = self.context_file
                        print(f"✓ 找到已保存的登录状态: {self.context_file}")
                    except Exception as e:
                        print(f"✗ 加载登录状态失败: {e}")
                
                context = await browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    storage_state=storage_state
                )
                
                page = await context.new_page()
                
                try:
                    print(f"正在打开MiniMax平台...")
                    await page.goto(self.url, wait_until='networkidle', timeout=30000)
                    await asyncio.sleep(2)
                    
                    login_needed = await self._check_login_needed(page)
                    
                    if login_needed:
                        print("\n" + "="*50)
                        print("⚠️  检测到需要登录")
                        print("="*50)
                        print("请在浏览器中完成登录操作")
                        print("登录成功后，请按回车键继续...")
                        print("="*50 + "\n")
                        
                        input()
                        
                        print("等待页面加载...")
                        await asyncio.sleep(2)
                        await page.goto(self.url, wait_until='networkidle', timeout=30000)
                        
                        login_still_needed = await self._check_login_needed(page)
                        if login_still_needed:
                            print("✗ 登录可能未成功，请重试")
                            await browser.close()
                            return None
                        
                        print("正在保存登录状态...")
                        await context.storage_state(path=self.context_file)
                        print(f"✓ 登录状态已保存到: {self.context_file}")
                    else:
                        print("✓ 已自动登录（使用保存的会话）")
                    
                    print("正在获取API使用量数据...")
                    usage_data = await self._extract_usage_data(page)
                    
                    await browser.close()
                    return usage_data
                    
                except Exception as e:
                    print(f"✗ 发生错误: {e}")
                    await browser.close()
                    return None
        
        return asyncio.run(_get_usage())
    
    async def _check_login_needed(self, page) -> bool:
        try:
            current_url = page.url
            if 'login' in current_url.lower() or 'auth' in current_url.lower():
                return True
            
            password_input = await page.query_selector('input[type="password"]')
            if password_input:
                return True
            
            login_button = await page.query_selector('button:has-text("登录"), button:has-text("Log in"), button:has-text("Sign in")')
            if login_button:
                return True
            
            if '/user-center/' not in current_url and '/payment/' not in current_url:
                return True
            
            import asyncio
            await asyncio.sleep(1)
            page_text = await page.evaluate('() => document.body.innerText')
            if '可用额度' in page_text or '当前使用' in page_text:
                return False
            
            return False
            
        except Exception as e:
            print(f"检查登录状态时出错: {e}")
            return True
    
    async def _extract_usage_data(self, page):
        data = await page.evaluate('''
            () => {
                const result = {
                    timestamp: new Date().toISOString(),
                    rawText: document.body.innerText
                };
                
                const quotaMatch = document.body.innerText.match(/可用额度[：:][^\\n]+/);
                result.availableQuota = quotaMatch ? quotaMatch[0].trim() : null;
                
                const endDateMatch = document.body.innerText.match(/截止日期[：:][^\\n]+/);
                result.endDate = endDateMatch ? endDateMatch[0].trim() : null;
                
                const usageMatch = document.body.innerText.match(/(\\d+% 已使用)/);
                result.usagePercentage = usageMatch ? usageMatch[1] : null;
                
                const timeWindowMatch = document.body.innerText.match(/(\\d{2}:\\d{2}-\\d{2}:\\d{2}\\(UTC\\+\\d\\))/);
                result.timeWindow = timeWindowMatch ? timeWindowMatch[1] : null;
                
                const resetMatch = document.body.innerText.match(/(\\d+\\s*小时\\s*\\d+\\s*分钟后重置)/);
                result.resetTime = resetMatch ? resetMatch[1] : null;
                
                return result;
            }
        ''')
        
        return self._parse_usage_data(data)
    
    def _parse_usage_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        parsed = {
            'timestamp': raw_data.get('timestamp'),
            'summary': {}
        }
        
        if raw_data.get('availableQuota'):
            quota_text = raw_data['availableQuota']
            prompts_match = re.search(r'(\d+)\s*prompts', quota_text)
            hours_match = re.search(r'(\d+)\s*小时', quota_text)
            
            parsed['summary']['total_prompts'] = int(prompts_match.group(1)) if prompts_match else None
            parsed['summary']['total_hours'] = int(hours_match.group(1)) if hours_match else None
            parsed['summary']['quota_text'] = quota_text
        
        if raw_data.get('endDate'):
            date_text = raw_data['endDate']
            date_match = re.search(r'(\d{2}/\d{2}/\d{4})', date_text)
            if date_match:
                try:
                    parsed['summary']['end_date'] = datetime.strptime(date_match.group(1), '%m/%d/%Y').strftime('%Y-%m-%d')
                except:
                    parsed['summary']['end_date'] = date_match.group(1)
            parsed['summary']['end_date_text'] = date_text
        
        if raw_data.get('usagePercentage'):
            percentage_text = raw_data['usagePercentage']
            percentage_match = re.search(r'(\d+)%', percentage_text)
            parsed['summary']['usage_percentage'] = int(percentage_match.group(1)) if percentage_match else 0
            parsed['summary']['usage_text'] = percentage_text
        
        if raw_data.get('timeWindow'):
            parsed['summary']['time_window'] = raw_data['timeWindow']
        
        if raw_data.get('resetTime'):
            parsed['summary']['reset_time'] = raw_data['resetTime']
        
        if parsed['summary'].get('total_prompts') and parsed['summary'].get('usage_percentage') is not None:
            used_prompts = int(parsed['summary']['total_prompts'] * parsed['summary']['usage_percentage'] / 100)
            remaining_prompts = parsed['summary']['total_prompts'] - used_prompts
            parsed['summary']['used_prompts'] = used_prompts
            parsed['summary']['remaining_prompts'] = remaining_prompts
        
        if parsed['summary'].get('total_hours') and parsed['summary'].get('usage_percentage') is not None:
            used_hours = round(parsed['summary']['total_hours'] * parsed['summary']['usage_percentage'] / 100, 2)
            remaining_hours = round(parsed['summary']['total_hours'] - used_hours, 2)
            parsed['summary']['used_hours'] = used_hours
            parsed['summary']['remaining_hours'] = remaining_hours
        
        return parsed
    
    def format_output(self, usage_data: Dict[str, Any]) -> None:
        if not usage_data:
            print("❌ 没有获取到数据")
            return
        
        print("\n" + "="*50)
        print("=== MiniMax API使用量信息 ===")
        print("="*50)
        print(f"⏰ 查询时间: {usage_data['timestamp']}")
        print(f"💳 可用额度: {usage_data['summary'].get('quota_text', 'N/A')}")
        print(f"📅 截止日期: {usage_data['summary'].get('end_date_text', 'N/A')}")
        print(f"📊 使用情况: {usage_data['summary'].get('usage_text', 'N/A')}")
        print(f"⏱️  时间窗口: {usage_data['summary'].get('time_window', 'N/A')}")
        print(f"🔄 重置时间: {usage_data['summary'].get('reset_time', 'N/A')}")
        
        if usage_data['summary'].get('total_prompts'):
            print(f"\n📋 详细数据:")
            print(f"  • 总prompts: {usage_data['summary']['total_prompts']}")
            print(f"  • 已用prompts: {usage_data['summary'].get('used_prompts', 0)}")
            print(f"  • 剩余prompts: {usage_data['summary'].get('remaining_prompts', 0)}")
        
        if usage_data['summary'].get('total_hours'):
            print(f"  • 总小时数: {usage_data['summary']['total_hours']}")
            print(f"  • 已用小时数: {usage_data['summary'].get('used_hours', 0)}")
            print(f"  • 剩余小时数: {usage_data['summary'].get('remaining_hours', 0)}")
        
        print("="*50)
    
    def save_to_file(self, usage_data: Dict[str, Any], filename: str) -> None:
        if usage_data:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(usage_data, f, ensure_ascii=False, indent=2)
            print(f"✓ 数据已保存到: {filename}")
    
    def clear_auth_state(self) -> None:
        if os.path.exists(self.context_file):
            os.remove(self.context_file)
            print(f"✓ 已清除登录状态: {self.context_file}")
        else:
            print(f"✗ 未找到登录状态文件: {self.context_file}")


class GLMMonitor(UsageMonitor):
    def __init__(self, cookies_file: str = 'glm_cookies.json'):
        self.cookies_file = cookies_file
        self.usage_url = 'https://bigmodel.cn/usercenter/glm-coding/usage'
    
    def get_usage(self, headless: bool = True, login: bool = False) -> Optional[Dict[str, Any]]:
        from playwright.sync_api import sync_playwright
        import time
        
        if login:
            return self._login_and_get_usage(headless=headless)
        else:
            return self._get_usage_auto(headless=headless)
    
    def _login_and_get_usage(self, headless: bool = False) -> Optional[Dict[str, Any]]:
        from playwright.sync_api import sync_playwright
        import time
        
        print("=" * 60)
        print("🚀 首次使用，需要微信扫码登录")
        print("=" * 60)
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context()
            page = context.new_page()
            
            try:
                page.goto(self.usage_url)
                print("📱 请在打开的浏览器中使用微信扫码登录...")
                print("✅ 登录成功后，插件将自动获取使用量数据")
                
                try:
                    page.wait_for_url('**/glm-coding/usage', timeout=300000)
                    print("✅ 登录成功！正在获取使用量数据...")
                    time.sleep(3)
                    
                except Exception as e:
                    print(f"⚠️  等待跳转超时: {e}")
                    print("📝 请确认是否已登录成功")
                    browser.close()
                    return None
                
                usage_data = self._extract_usage_data(page)
                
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
    
    def _get_usage_auto(self, headless: bool = True) -> Optional[Dict[str, Any]]:
        from playwright.sync_api import sync_playwright
        import time
        
        try:
            with open(self.cookies_file, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
        except FileNotFoundError:
            print(f"❌ 未找到 cookies 文件: {self.cookies_file}")
            print("💡 请使用 --login 参数首次登录")
            return None
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context()
            context.add_cookies(cookies)
            page = context.new_page()
            
            try:
                print("🔄 正在获取使用量数据...")
                page.goto(self.usage_url)
                
                page.wait_for_load_state('networkidle', timeout=10000)
                time.sleep(2)
                
                usage_data = self._extract_usage_data(page)
                
                browser.close()
                return usage_data
                
            except Exception as e:
                print(f"❌ 获取数据失败: {e}")
                browser.close()
                return None
    
    def _extract_usage_data(self, page) -> Dict[str, Any]:
        data = page.evaluate('''
            () => {
                const text = document.body.innerText;
                
                const result = {
                    timestamp: new Date().toISOString(),
                    raw_data: text
                };
                
                const fiveHourMatch = text.match(/每5小时使用限额\\s*(\\d+)\\s*%\\s*已使用\\s*重置时间：([^\\n]+)/);
                if (fiveHourMatch) {
                    result.five_hour = {
                        percent: fiveHourMatch[1],
                        reset_time: fiveHourMatch[2].trim()
                    };
                }
                
                const mcpMatch = text.match(/MCP每月额度\\s*(\\d+)\\s*%\\s*已使用\\s*(\\d+\\s*\\/\\s*\\d+\\s*次)\\s*重置时间：([^\\n]+)/);
                if (mcpMatch) {
                    result.mcp_monthly = {
                        percent: mcpMatch[1],
                        usage: mcpMatch[2],
                        reset_time: mcpMatch[3].trim()
                    };
                }
                
                const tokensMatch = text.match(/TOKENS总量\\s*([\\d,]+)/);
                if (tokensMatch) {
                    result.tokens = tokensMatch[1];
                }
                
                const updateMatch = text.match(/最近更新时间：([^\\n]+)/);
                if (updateMatch) {
                    result.update_time = updateMatch[1].trim();
                }
                
                return result;
            }
        ''')
        
        return data
    
    def format_output(self, usage_data: Dict[str, Any]) -> None:
        if not usage_data:
            print("❌ 没有获取到数据")
            return
        
        print("\n" + "=" * 60)
        print("📊 GLM API 使用量统计")
        print("=" * 60)
        print(f"🕐 获取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📅 数据更新: {usage_data.get('update_time', '未知')}")
        print("-" * 60)
        
        if 'five_hour' in usage_data:
            fh = usage_data['five_hour']
            print(f"⏱️  每5小时使用限额:")
            print(f"   已使用: {fh['percent']}%")
            print(f"   重置时间: {fh['reset_time']}")
            print()
        
        if 'mcp_monthly' in usage_data:
            mcp = usage_data['mcp_monthly']
            print(f"📦 MCP每月额度:")
            print(f"   已使用: {mcp['percent']}% ({mcp['usage']})")
            print(f"   重置时间: {mcp['reset_time']}")
            print()
        
        if 'tokens' in usage_data:
            print(f"🔢 TOKENS总量: {usage_data['tokens']}")
            print()
        
        print("=" * 60)
        print("💡 提示: 数据非实时，约延迟1小时")
        print("=" * 60)
    
    def save_to_file(self, usage_data: Dict[str, Any], filename: str) -> None:
        if usage_data:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(usage_data, f, ensure_ascii=False, indent=2)
            print(f"✅ 数据已保存到 {filename}")
    
    def clear_auth_state(self) -> None:
        if os.path.exists(self.cookies_file):
            os.remove(self.cookies_file)
            print(f"✓ 已清除登录状态: {self.cookies_file}")
        else:
            print(f"✗ 未找到登录状态文件: {self.cookies_file}")


class MonitorFactory:
    @staticmethod
    def create_monitor(platform: Platform, **kwargs) -> UsageMonitor:
        if platform == Platform.GLM:
            cookies_file = kwargs.get('cookies_file', 'glm_cookies.json')
            return GLMMonitor(cookies_file=cookies_file)
        elif platform == Platform.MINIMAX:
            context_file = kwargs.get('context_file', './minimax_auth_state.json')
            return MiniMaxMonitor(context_file=context_file)
        else:
            raise ValueError(f"不支持的平台: {platform}")


class UsageMonitorCLI:
    def __init__(self):
        self.parser = self._create_parser()
    
    def _create_parser(self) -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            description='API使用量监控插件 - 支持GLM和MiniMax平台',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
使用示例:
  MiniMax平台:
    python usage_monitor.py --platform minimax
  
  GLM平台（首次登录）:
    python usage_monitor.py --platform glm --login
  
  GLM平台（自动获取）:
    python usage_monitor.py --platform glm
  
  保存数据到文件:
    python usage_monitor.py --platform glm --save
  
  清除登录状态:
    python usage_monitor.py --platform glm --clear-auth
            """
        )
        
        parser.add_argument(
            '--platform', '-p',
            type=str,
            choices=['glm', 'minimax'],
            required=True,
            help='选择监控平台 (glm/minimax)'
        )
        
        parser.add_argument(
            '--login',
            action='store_true',
            help='首次使用，需要登录（仅GLM平台支持）'
        )
        
        parser.add_argument(
            '--no-headless',
            action='store_true',
            help='显示浏览器窗口（默认无头模式）'
        )
        
        parser.add_argument(
            '--save',
            action='store_true',
            help='保存数据到文件'
        )
        
        parser.add_argument(
            '--output', '-o',
            type=str,
            default='usage_data.json',
            help='输出文件名（默认: usage_data.json）'
        )
        
        parser.add_argument(
            '--clear-auth',
            action='store_true',
            help='清除保存的登录状态'
        )
        
        return parser
    
    def run(self) -> Optional[Dict[str, Any]]:
        args = self.parser.parse_args()
        
        platform = Platform(args.platform.lower())
        
        try:
            monitor = MonitorFactory.create_monitor(platform)
        except ValueError as e:
            print(f"❌ {e}")
            return None
        
        if args.clear_auth:
            monitor.clear_auth_state()
            return None
        
        if args.login and platform == Platform.MINIMAX:
            print("⚠️  MiniMax平台不需要 --login 参数，首次运行会自动提示登录")
            args.login = False
        
        usage_data = None
        
        if isinstance(monitor, GLMMonitor):
            usage_data = monitor.get_usage(
                headless=not args.no_headless,
                login=args.login
            )
        else:
            usage_data = monitor.get_usage(headless=not args.no_headless)
        
        if usage_data:
            monitor.format_output(usage_data)
            
            if args.save:
                monitor.save_to_file(usage_data, args.output)
            
            return usage_data
        else:
            print("❌ 获取数据失败！")
            return None


def main():
    cli = UsageMonitorCLI()
    return cli.run()


if __name__ == '__main__':
    main()
