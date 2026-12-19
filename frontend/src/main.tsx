import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RepositoryList } from "./pages/RepositoryList";
import { RepositoryDetail } from "./pages/RepositoryDetail";
import "./styles.css";
const client = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 10000 } },
});
createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={client}>
      <BrowserRouter>
        <header className="site-header">
          <Link to="/" className="brand">
            <span className="logo">◈</span> Codebase Archaeologist
          </Link>
          <span className="local">Local workspace</span>
        </header>
        <Routes>
          <Route path="/" element={<RepositoryList />} />
          <Route path="/repos/:id" element={<RepositoryDetail />} />
          <Route
            path="*"
            element={
              <main>
                Page not found. <Link to="/">Return home</Link>
              </main>
            }
          />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
