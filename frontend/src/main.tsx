import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { App } from "./App";
import { ApiStatusProvider } from "./contexts/ApiStatusProvider";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <ApiStatusProvider>
        <App />
      </ApiStatusProvider>
    </BrowserRouter>
  </StrictMode>,
);
