"""快速测试：只跑模板模式相关的4个测试，不跑LLM"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tests.test_p1_full import (
    test_template_mode,
    test_progress_callback,
    test_thread_safety,
    test_quality_scoring,
    test_results,
)

def main():
    print("\n" + "=" * 60)
    print("  ⚡ P1 快速测试（跳过LLM）")
    print("=" * 60)

    test("模板模式生成", test_template_mode)
    test("进度回调功能", test_progress_callback)
    test("线程安全机制", test_thread_safety)
    test("质量评分体系", test_quality_scoring)

    print("\n" + "=" * 60)
    print("  📊 测试结果")
    print("=" * 60)
    passed = sum(1 for _, s, _ in test_results if s == "PASS")
    failed = sum(1 for _, s, _ in test_results if s == "FAIL")
    for name, status, msg in test_results:
        icon = {"PASS": "✅", "FAIL": "❌"}.get(status, "❓")
        print(f"  {icon} {name}: {status}")
        if msg and status != "PASS":
            print(f"     {msg}")
    print(f"\n  通过: {passed}/{len(test_results)}")
    if failed == 0:
        print("  🎉 全部通过！")
    else:
        sys.exit(1)

def test(name, func):
    print(f"\n--- {name} ---")
    try:
        func()
        test_results.append((name, "PASS", ""))
    except AssertionError as e:
        test_results.append((name, "FAIL", str(e)))
        print(f"  FAIL: {e}")
    except Exception as e:
        test_results.append((name, "ERROR", str(e)))
        print(f"  ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
