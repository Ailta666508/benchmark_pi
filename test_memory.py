from dotenv import load_dotenv
load_dotenv()

from memory import Mem0Manager


def main():
    mm = Mem0Manager()
    uid = "pi-pench-test"

    print("=== 添加记忆 ===")
    mm.add("我喜欢用 Python 写代码", uid)
    mm.add("我的项目名叫 pi-pench", uid)
    mm.add("我偏好深色主题的编辑器", uid)

    print("\n=== 搜索记忆 ===")
    results = mm.search("编程语言偏好", uid)
    for r in results:
        print(f"  - {r.get('memory', r)}")

    print("\n=== 所有记忆 ===")
    all_mem = mm.get_all(uid)
    if isinstance(all_mem, list):
        for m in all_mem:
            print(f"  [{m.get('id','?')[:8]}] {m.get('memory', m)}")
    else:
        print(all_mem)

    print("\n✅ Mem0 集成测试完成")


if __name__ == "__main__":
    main()
