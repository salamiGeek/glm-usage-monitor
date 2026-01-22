#!/usr/bin/env python3
"""
MiniMax API使用量监控插件
使用Playwright自动化登录并获取API使用量信息
支持保存和自动加载登录状态
"""

import asyncio
import json
import re
import os
from playwright.async_api import async_playwright
from datetime import datetime


class MiniMaxUsageMonitor:
    def __init__(self, headless=False, context_file="./minimax_auth_state.json"):
        """
        初始化监控器
        
        Args:
            headless: 是否使用无头模式（默认False，显示浏览器窗口）
            context_file: 登录状态保存文件路径
        """
        self.headless = headless
        self.context_file = context_file
        self.url = "https://platform.minimaxi.com/user-center/payment/coding-plan"
        
        # 确保状态文件目录存在
        context_dir = os.path.dirname(self.context_file)
        if context_dir and not os.path.exists(context_dir):
            os.makedirs(context_dir)
        
    async def get_usage_data(self):
        """
        获取API使用量数据
        
        Returns:
            dict: 包含使用量信息的字典
        """
        async with async_playwright() as p:
            # 启动浏览器
            browser = await p.chromium.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox'
                ]
            )
            
            # 检查是否存在已保存的登录状态
            storage_state = None
            if os.path.exists(self.context_file):
                try:
                    storage_state = self.context_file
                    print(f"✓ 找到已保存的登录状态: {self.context_file}")
                except Exception as e:
                    print(f"✗ 加载登录状态失败: {e}")
            
            # 创建上下文
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                storage_state=storage_state
            )
            
            page = await context.new_page()
            
            try:
                print(f"正在打开MiniMax平台...")
                await page.goto(self.url, wait_until='networkidle', timeout=30000)
                
                # 等待页面加载
                await asyncio.sleep(2)
                
                # 检查是否需要登录
                login_needed = await self._check_login_needed(page)
                
                if login_needed:
                    print("\n" + "="*50)
                    print("⚠️  检测到需要登录")
                    print("="*50)
                    print("请在浏览器中完成登录操作")
                    print("登录成功后，请按回车键继续...")
                    print("="*50 + "\n")
                    
                    # 等待用户按回车
                    input()
                    
                    # 等待登录完成并跳转到目标页面
                    print("等待页面加载...")
                    await asyncio.sleep(2)
                    await page.goto(self.url, wait_until='networkidle', timeout=30000)
                    
                    # 再次检查登录状态
                    login_still_needed = await self._check_login_needed(page)
                    if login_still_needed:
                        print("✗ 登录可能未成功，请重试")
                        await browser.close()
                        return None
                    
                    # 保存登录状态
                    print("正在保存登录状态...")
                    await context.storage_state(path=self.context_file)
                    print(f"✓ 登录状态已保存到: {self.context_file}")
                else:
                    print("✓ 已自动登录（使用保存的会话）")
                
                # 提取使用量数据
                print("正在获取API使用量数据...")
                usage_data = await self._extract_usage_data(page)
                
                await browser.close()
                return usage_data
                
            except Exception as e:
                print(f"✗ 发生错误: {e}")
                await browser.close()
                return None
    
    async def _check_login_needed(self, page):
        """
        检查是否需要登录
        
        Returns:
            bool: True表示需要登录，False表示已登录
        """
        try:
            # 检查URL是否跳转到登录页面
            current_url = page.url
            if 'login' in current_url.lower() or 'auth' in current_url.lower():
                return True
            
            # 检查页面中是否存在密码输入框
            password_input = await page.query_selector('input[type="password"]')
            if password_input:
                return True
            
            # 检查是否存在登录按钮
            login_button = await page.query_selector('button:has-text("登录"), button:has-text("Log in"), button:has-text("Sign in")')
            if login_button:
                return True
            
            # 检查是否在正确的页面
            if '/user-center/' not in current_url and '/payment/' not in current_url:
                # 如果不在目标页面，可能需要登录或重定向
                return True
            
            # 检查页面是否包含使用量信息
            await asyncio.sleep(1)
            page_text = await page.evaluate('() => document.body.innerText')
            if '可用额度' in page_text or '当前使用' in page_text:
                return False
            
            return False
            
        except Exception as e:
            print(f"检查登录状态时出错: {e}")
            return True
    
    async def _extract_usage_data(self, page):
        """从页面提取使用量数据"""
        
        # 使用JavaScript提取数据
        data = await page.evaluate('''
            () => {
                const result = {
                    timestamp: new Date().toISOString(),
                    rawText: document.body.innerText
                };
                
                // 提取可用额度
                const quotaMatch = document.body.innerText.match(/可用额度[：:][^\\n]+/);
                result.availableQuota = quotaMatch ? quotaMatch[0].trim() : null;
                
                // 提取截止日期
                const endDateMatch = document.body.innerText.match(/截止日期[：:][^\\n]+/);
                result.endDate = endDateMatch ? endDateMatch[0].trim() : null;
                
                // 提取使用百分比
                const usageMatch = document.body.innerText.match(/(\\d+% 已使用)/);
                result.usagePercentage = usageMatch ? usageMatch[1] : null;
                
                // 提取时间窗口
                const timeWindowMatch = document.body.innerText.match(/(\\d{2}:\\d{2}-\\d{2}:\\d{2}\\(UTC\\+\\d\\))/);
                result.timeWindow = timeWindowMatch ? timeWindowMatch[1] : null;
                
                // 提取重置时间
                const resetMatch = document.body.innerText.match(/(\\d+\\s*小时\\s*\\d+\\s*分钟后重置)/);
                result.resetTime = resetMatch ? resetMatch[1] : null;
                
                return result;
            }
        ''')
        
        # 解析和格式化数据
        parsed_data = self._parse_usage_data(data)
        
        return parsed_data
    
    def _parse_usage_data(self, raw_data):
        """解析和格式化使用量数据"""
        parsed = {
            'timestamp': raw_data.get('timestamp'),
            'summary': {}
        }
        
        # 解析可用额度
        if raw_data.get('availableQuota'):
            quota_text = raw_data['availableQuota']
            # 提取prompts数量
            prompts_match = re.search(r'(\d+)\s*prompts', quota_text)
            # 提取小时数
            hours_match = re.search(r'(\d+)\s*小时', quota_text)
            
            parsed['summary']['total_prompts'] = int(prompts_match.group(1)) if prompts_match else None
            parsed['summary']['total_hours'] = int(hours_match.group(1)) if hours_match else None
            parsed['summary']['quota_text'] = quota_text
        
        # 解析截止日期
        if raw_data.get('endDate'):
            date_text = raw_data['endDate']
            date_match = re.search(r'(\d{2}/\d{2}/\d{4})', date_text)
            if date_match:
                try:
                    parsed['summary']['end_date'] = datetime.strptime(date_match.group(1), '%m/%d/%Y').strftime('%Y-%m-%d')
                except:
                    parsed['summary']['end_date'] = date_match.group(1)
            parsed['summary']['end_date_text'] = date_text
        
        # 解析使用百分比
        if raw_data.get('usagePercentage'):
            percentage_text = raw_data['usagePercentage']
            percentage_match = re.search(r'(\d+)%', percentage_text)
            parsed['summary']['usage_percentage'] = int(percentage_match.group(1)) if percentage_match else 0
            parsed['summary']['usage_text'] = percentage_text
        
        # 解析时间窗口
        if raw_data.get('timeWindow'):
            parsed['summary']['time_window'] = raw_data['timeWindow']
        
        # 解析重置时间
        if raw_data.get('resetTime'):
            parsed['summary']['reset_time'] = raw_data['resetTime']
        
        # 计算剩余额度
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
    
    def clear_auth_state(self):
        """清除保存的登录状态"""
        if os.path.exists(self.context_file):
            os.remove(self.context_file)
            print(f"✓ 已清除登录状态: {self.context_file}")
        else:
            print(f"✗ 未找到登录状态文件: {self.context_file}")


async def main():
    """主函数"""
    print("=== MiniMax API使用量监控 ===\n")
    
    # 创建监控器实例
    monitor = MiniMaxUsageMonitor(
        headless=False,  # 首次使用设为False，后续可改为True实现全自动
        context_file="./minimax_auth_state.json"
    )
    
    # 获取使用量数据
    usage_data = await monitor.get_usage_data()
    
    if usage_data:
        print("\n" + "="*50)
        print("=== API使用量信息 ===")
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
        
        # 保存到JSON文件
        output_file = 'minimax_usage.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(usage_data, f, ensure_ascii=False, indent=2)
        print(f"\n✓ 数据已保存到: {output_file}")
        
        return usage_data
    else:
        print("\n✗ 获取数据失败！")
        return None


def get_usage_sync():
    """同步版本的获取函数"""
    return asyncio.run(main())


def clear_login_state():
    """清除登录状态（同步版本）"""
    monitor = MiniMaxUsageMonitor()
    monitor.clear_auth_state()


if __name__ == "__main__":
    # 运行主函数
    asyncio.run(main())
