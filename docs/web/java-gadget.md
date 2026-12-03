# 恶意序列化对象与利用链（Gadget）— 从玩具示例到 CC6

> 2026-12-03 学习笔记。配合 [Shiro-550](shiro-550.md) / [Shiro-721](shiro-721.md) 阅读——理解"恶意序列化对象到底是什么、怎么触发"，反序列化漏洞才算真正通透。

---

## 一、前置：序列化是什么

Java 序列化把**任意对象图**变成字节流，反序列化再还原：

```java
ObjectOutputStream.writeObject(obj)  // 对象 → 字节流（ysoserial 干的事）
ObjectInputStream.readObject()       // 字节流 → 对象（受害服务端干的事）
```

ysoserial 生成的 `payload.bin`（文件头 `ac ed 00 05`）就是一串合法序列化字节流——里面存的**不是 shellcode，而是一组精心挑选、互相引用的 Java 对象**。

## 二、恶意序列化对象 = 对象图陷阱

关键认知：**攻击者只负责"摆骨牌"，推倒骨牌的是服务器自己的正常动作。** 陷阱里每个类都是正常的、公开的类，恶意在于**引用关系串成了连锁调用**。

### 迷你示例：一个会"自动下单"的订单类

```java
class Order implements Serializable {
    String dish;                       // 菜名 = 要执行的命令（藏在字段值里）
    Order(String dish) { this.dish = dish; }

    public int hashCode() {            // 这个类唯一的"特殊"之处
        Kitchen.cook(dish);            // 算哈希时顺手"下单做菜"
        return 1;
    }
}
// HashSet set = new HashSet(); set.add(new Order("恶意命令"));
// 序列化 set → 发给服务端 → readObject() 还原 HashSet → 自动算 hashCode → 做菜(命令执行)
```

输出（演示程序实测）：

```text
【攻击者】把订单藏进 HashSet，序列化成字节流
  >> Order.hashCode() 被调用        ← set.add() 时就响了一次
【服务端】只做"还原数据"：readObject()
  >> Order.hashCode() 被调用        ← 还原 HashSet 时再次触发 💥
  还原完成
```

**触发链条**：`readObject()`（正常动作）→ 重建 HashSet 必须算哈希（JDK 规则，必然）→ `hashCode()` 里埋着 `cook(命令)` → 命令执行。服务端没有一行恶意代码，恶意 100% 在寄来的字节流里。

### 类比

- 邮寄一个伪装成普通家具的折叠桌（对象图），仓库管理员"把家具还原摆好"（`readObject`）
- 摆的过程中一碰桌子（`hashCode` 被自动调用），桌子翻面弹出夹层里的东西（命令执行）
- **触发者是仓库的正常工作流程，陷阱只是设计成"这个流程一定会碰我"**

## 三、真实 CC6 利用链（ysoserial CommonsCollections6）

```text
HashSet.readObject()
  → TiedMapEntry.hashCode()        （对应 Order：会被自动调用的方法）
    → LazyMap.get()                 （装饰器模式被滥用：key 不存在触发 factory）
      → ChainedTransformer.transform()
        → InvokerTransformer 链      （反射逐步拼出 getRuntime().exec(命令)）
```

- 每一环都是"上一环的正常动作必然会调用我"
- 命令字符串藏在 `InvokerTransformer` 的参数数组里（同 `Order.dish`）
- 另一条常见链 **CommonsBeanutils1** 终点不同：`TemplatesImpl._bytecodes` 加载恶意字节码，效果同样是 RCE

### 双触发问题与 ysoserial 的处理

`set.add()` 时 `hashCode()` 就会响——生成工具可能"自己炸自己"。CC6 的真实做法：

1. 先放一个**无害的占位 Transformer 链**，把元素安全塞进 HashSet
2. 塞完后用**反射把真正的恶意链换进去**
3. 再序列化输出——生成阶段不触发，服务端反序列化阶段才触发

## 四、"魔法方法"触发的本质

利用链能成立的两个条件：

1. **入口**：反序列化重建对象时会被**必然自动调用**的方法（`readObject` / `hashCode` / `toString` / `readResolve`...）
2. **接力**：从入口到 `Runtime.exec`（或 `TemplatesImpl` 加载）之间每个类的调用路径都是"正常逻辑必然经过"

实验体会（改玩具代码）：把 `hashCode` 改名 `evil()` → 全部失效；把 `HashSet` 换 `ArrayList` → 反序列化不再触发——**触发依赖容器内部逻辑，方法名必须正好是会被自动调用的那个**。

## 五、防御

1. **不反序列化不可信数据**（根本）
2. `ObjectInputFilter`（JDK 9+）白名单校验类型
3. 升级依赖库让"中间环"失效（CC 3.2.2 默认禁用 `InvokerTransformer` 序列化）
4. Shiro 场景：换随机密钥 + 升级版本（详见 [Shiro-550](shiro-550.md) 修复节）

## 面试速答

> 恶意序列化对象是一串合法对象组成的"连环陷阱"字节流：每个类都正常，但引用关系串成利用链（Gadget），反序列化重建对象时 JDK/容器的内部逻辑会自动调用"魔法方法"（如 `hashCode`），一环扣一环指向 `Runtime.exec`，在服务端"还原数据"的正常流程中完成 RCE。ysoserial 是现成利用链收集器，CC6 用 `HashSet→TiedMapEntry→LazyMap→ChainedTransformer→exec`，CB1 用 `TemplatesImpl` 加载字节码。

## 参考

- ysoserial: https://github.com/frohoff/ysoserial
- 靶场实操：[Shiro-550 rememberMe RCE](shiro-550.md)（用真实 shiro-core 1.2.4 触发 CC6 / CB1）
