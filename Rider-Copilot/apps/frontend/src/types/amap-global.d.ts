/** 仅声明本项目中用到的 AMap 2.0 子集，避免引入完整 @types 包 */
export {}

declare global {
  interface Window {
    AMap?: {
      Map: new (
        container: string | HTMLElement,
        opts?: Record<string, unknown>,
      ) => {
        clearMap(): void
        add(overlay: object): void
        setFitView(
          overlays?: object[] | null,
          immediately?: boolean,
          avoid?: number[],
          maxZoom?: number,
        ): void
        destroy(): void
      }
      Polyline: new (opts: Record<string, unknown>) => object
      Marker: new (opts: Record<string, unknown>) => {
        on(event: string, handler: () => void): void
      }
    }
  }
}
