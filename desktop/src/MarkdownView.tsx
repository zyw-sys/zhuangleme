import { Children, isValidElement, useState, type ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";

function getText(node: ReactNode): string {
  if (node == null || typeof node === "boolean") return "";
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(getText).join("");
  if (isValidElement<{ children?: ReactNode }>(node)) return getText(node.props.children);
  return "";
}

function CodeBlock({ children, className }: { children: ReactNode; className?: string }) {
  const [copied, setCopied] = useState(false);
  const text = getText(children).replace(/\n$/, "");

  return (
    <div style={{ position: "relative" }}>
      <button
        className="btn btn-ghost copy-btn"
        style={{ padding: "4px 10px", fontSize: 12 }}
        onClick={async () => {
          await navigator.clipboard.writeText(text);
          setCopied(true);
          setTimeout(() => setCopied(false), 1500);
        }}
      >
        {copied ? "已复制" : "复制"}
      </button>
      <pre className={className}>
        <code>{children}</code>
      </pre>
    </div>
  );
}

export function MarkdownView({ content }: { content: string }) {
  return (
    <div className="md-body">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeHighlight]}
        components={{
          pre: ({ children }) => {
            const child = Children.toArray(children)[0];
            const className =
              isValidElement<{ className?: string }>(child) ? child.props.className : undefined;
            const codeChildren = isValidElement<{ children?: ReactNode }>(child)
              ? child.props.children
              : children;
            return <CodeBlock className={className}>{codeChildren}</CodeBlock>;
          },
          a: ({ href, children }) => (
            <a
              href={href}
              onClick={(e) => {
                e.preventDefault();
                if (href) {
                  if (window.zhuangleme) window.zhuangleme.openExternal(href);
                  else window.open(href, "_blank");
                }
              }}
              style={{ color: "var(--coral)", fontWeight: 600 }}
            >
              {children}
            </a>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
