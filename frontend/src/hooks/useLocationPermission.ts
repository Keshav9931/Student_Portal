import { useCallback, useEffect, useState } from "react";
import * as Location from "expo-location";

export type LocationPermissionStatus = "undetermined" | "granted" | "denied" | "checking";

/**
 * Wraps expo-location's foreground permission flow. This triggers the
 * OS-level "Allow [app] to use your location?" prompt -- a real device
 * permission, distinct from the Google account data-sharing consent.
 */
export function useLocationPermission() {
  const [status, setStatus] = useState<LocationPermissionStatus>("checking");

  const checkStatus = useCallback(async () => {
    const { status: current } = await Location.getForegroundPermissionsAsync();
    setStatus(current === "granted" ? "granted" : current === "denied" ? "denied" : "undetermined");
  }, []);

  useEffect(() => {
    checkStatus();
  }, [checkStatus]);

  const requestPermission = useCallback(async () => {
    const { status: result } = await Location.requestForegroundPermissionsAsync();
    setStatus(result === "granted" ? "granted" : "denied");
    return result === "granted";
  }, []);

  return { status, requestPermission, refresh: checkStatus };
}
