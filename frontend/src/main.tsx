import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { App } from "./App";
import { ApiStatusProvider } from "./contexts/ApiStatusProvider";
import { AuthProvider } from "./contexts/AuthProvider";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <ApiStatusProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </ApiStatusProvider>
    </BrowserRouter>
  </StrictMode>,
);
