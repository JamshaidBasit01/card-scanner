"use client";
import { createContext, useCallback, useContext, useState } from "react";

type Push = (msg: string) => void;
const Ctx = createContext<Push>(() => {});
export const useToast = () => useContext(Ctx);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<{ id: number; msg: string }[]>([]);
  const push = useCallback<Push>((msg) => {
    const id = Date.now() + Math.random();
    setItems((l) => [...l, { id, msg }]);
    setTimeout(() => setItems((l) => l.filter((t) => t.id !== id)), 2400);
  }, []);
  return (
    <Ctx.Provider value={push}>
      {children}
      {items.map((t) => (
        <div key={t.id} className="toast" role="status">
          {t.msg}
        </div>
      ))}
    </Ctx.Provider>
  );
}
