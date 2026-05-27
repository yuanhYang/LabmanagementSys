/**
 * SSE/流式文本「打字机」队列（入队 + 定时逐字消费）。
 *
 * 重要：不得在「同一轮同步 JS」里对队列调用 flush join ——
 * 若在 SSE 循环刚刚把大量 token 入队后立刻 done()，setTimeout 里的 runTick 还没执行，
 * 会表现为「运行中无输出、结束一次性整段出现」。
 * 因此用 closeIncoming() + waitUntilDrained() 让定时器把字自然吐完，再切 Markdown。
 *
 * 另：仅依赖 setTimeout(0) 启动消费时，会排在当前任务之后所有微任务（含 await nextTick）之后；
 * ChatBox 在每条 token 末尾会 await setTimeout(0) 让出宏任务，与本类 start() 内同步吐首字配合，避免「先入满队再动」。
 */
export class TypewriterQueue {
  private readonly queue: string[] = []
  private consuming = false
  /** 为 true 表示不会再有新的 add（例如已收到 SSE done），队列为空时应停表 */
  private incomingClosed = false
  private timer: ReturnType<typeof setTimeout> | null = null

  private static readonly TARGET_DRAIN_MS = 2000
  private static readonly MIN_MS = 10
  private static readonly MAX_MS = 200
  private static readonly IDLE_MS = 40

  private readonly onConsume: (str: string) => void
  private readonly onBacklog?: (len: number) => void

  constructor(onConsume: (str: string) => void, onBacklog?: (len: number) => void) {
    this.onConsume = onConsume
    this.onBacklog = onBacklog
  }

  get backlogLength(): number {
    return this.queue.length
  }

  private notifyBacklog() {
    this.onBacklog?.(this.queue.length)
  }

  private dynamicDelayMs(): number {
    const len = this.queue.length
    if (len <= 0) return TypewriterQueue.IDLE_MS
    // 队列很短时避免间隔大到异常；用 max(len,k) 拉平
    const ms = TypewriterQueue.TARGET_DRAIN_MS / Math.max(len, 8)
    return Math.min(TypewriterQueue.MAX_MS, Math.max(TypewriterQueue.MIN_MS, ms))
  }

  add(text: string) {
    if (!text) return
    for (const ch of text) {
      this.queue.push(ch)
    }
    this.notifyBacklog()
    if (this.consuming) {
      this.kick()
    }
  }

  start() {
    if (this.consuming) return
    this.consuming = true
    // 同步吐出队列中的第一个字符：若仅靠 setTimeout(0)，会排在「本段 SSE 解析产生的全部微任务」之后，
    // 表现为整段入队完毕才开始动；首字同步可立刻触发 Vue 更新与滚动。
    if (this.queue.length > 0) {
      const ch = this.queue.shift()!
      this.onConsume(ch)
      this.notifyBacklog()
    }
    this.kick()
  }

  /**
   * 标记服务端流已结束：队列排空后自动 stop，不再 IDLE 空转。
   * 应在外层收到 event: done 时调用，且 finally 里再 await waitUntilDrained()。
   */
  closeIncoming() {
    this.incomingClosed = true
    this.kick()
  }

  private kick() {
    if (this.timer != null) return
    this.timer = setTimeout(() => this.runTick(), 0)
  }

  private runTick() {
    this.timer = null

    if (this.consuming && this.queue.length > 0) {
      const ch = this.queue.shift()!
      this.onConsume(ch)
      this.notifyBacklog()
    }

    if (this.incomingClosed && this.queue.length === 0) {
      this.consuming = false
      this.notifyBacklog()
      return
    }

    if (!this.consuming) return

    const delay = this.queue.length > 0 ? this.dynamicDelayMs() : TypewriterQueue.IDLE_MS
    this.timer = setTimeout(() => this.runTick(), delay)
  }

  /** 等 closeIncoming 之后队列被定时器自然耗尽（给主线程机会渲染每一小步） */
  waitUntilDrained(): Promise<void> {
    return new Promise(resolve => {
      const step = () => {
        if (!this.consuming && this.queue.length === 0) {
          resolve()
          return
        }
        setTimeout(step, 8)
      }
      step()
    })
  }

  /**
   * 异常/中止：立即停止并一次性输出剩余（用户仍希望看到已收到的片段）
   */
  flushImmediate() {
    this.consuming = false
    this.incomingClosed = true
    if (this.timer != null) {
      clearTimeout(this.timer)
      this.timer = null
    }
    if (this.queue.length > 0) {
      this.onConsume(this.queue.join(''))
      this.queue.length = 0
    }
    this.notifyBacklog()
  }

  dispose() {
    this.consuming = false
    this.incomingClosed = false
    if (this.timer != null) {
      clearTimeout(this.timer)
      this.timer = null
    }
    this.queue.length = 0
    this.notifyBacklog()
  }
}
