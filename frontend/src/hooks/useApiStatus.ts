import { useContext } from "react";
import { ApiStatusContext } from "../contexts/apiStatusContext";

export function useApiStatus() {
  const value = useContext(ApiStatusContext);
  if (!value) throw new Error("useApiStatus harus dipakai di dalam ApiStatusProvider");
  return value;
}
