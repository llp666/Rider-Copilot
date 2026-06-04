import { create } from 'zustand'
import type { RiderRouteResponse } from '../types/rider'

interface RouteStore {
  route: RiderRouteResponse | null
  setRoute: (route: RiderRouteResponse | null) => void
}

export const useRouteStore = create<RouteStore>(set => ({
  route: null,
  setRoute: route => set({ route }),
}))
