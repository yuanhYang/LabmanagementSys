/// <reference types="vite/client" />

/** markdown-it-katex 无官方 @types，避免隐式 any */
declare module 'markdown-it-katex'

declare module '*.vue' {
    import type { DefineComponent } from 'vue'
    const component: DefineComponent<{}, {}, any>
    export default component
}
