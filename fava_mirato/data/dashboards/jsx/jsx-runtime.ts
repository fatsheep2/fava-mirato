export namespace JSX {
  export const h = (type: any, config: any, ...children: any[]) => {
    if (typeof type === "function") {
      const props = { ...config };
      props.children = children;
      const result = type(props);
      return result;
    }
    return { type, children, props: config };
  };
}

declare global {
  namespace JSX {
    interface IntrinsicElements {
      // 可以在这里定义HTML元素的类型
    }
    interface ElementChildrenAttribute {
      children: {};
    }
  }
}
