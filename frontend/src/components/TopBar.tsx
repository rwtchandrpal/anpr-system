import { createContext, type ReactNode, useContext } from "react";
import { createPortal } from "react-dom";

/** The spot in the app's top bar where a page can show its own status items. */
export const TopBarSlotContext = createContext<HTMLElement | null>(null);

/** Shows its children in the top bar (next to the clock) while the page is open. */
export function TopBarItem({ children }: { children: ReactNode }) {
  const slot = useContext(TopBarSlotContext);
  return slot ? createPortal(children, slot) : null;
}
