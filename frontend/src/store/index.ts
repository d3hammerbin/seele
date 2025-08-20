import { configureStore } from '@reduxjs/toolkit';
import authSlice from './slices/authSlice';
import uiSlice from './slices/uiSlice';
import serverSlice from './slices/serverSlice';
import resourceSlice from './slices/resourceSlice';

export const store = configureStore({
  reducer: {
    auth: authSlice,
    ui: uiSlice,
    servers: serverSlice,
    resources: resourceSlice,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['persist/PERSIST', 'persist/REHYDRATE'],
      },
    }),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;