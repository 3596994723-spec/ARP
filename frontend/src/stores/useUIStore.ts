import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface UIState {
  sidebarCollapsed: boolean;
  chatSidebarCollapsed: boolean;
  mobileSidebarOpen: boolean;
  theme: 'light' | 'dark';
  modals: Record<string, boolean>;
  
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  toggleChatSidebar: () => void;
  setChatSidebarCollapsed: (collapsed: boolean) => void;
  openMobileSidebar: () => void;
  closeMobileSidebar: () => void;
  toggleMobileSidebar: () => void;
  openModal: (name: string) => void;
  closeModal: (name: string) => void;
  toggleModal: (name: string) => void;
  setTheme: (theme: 'light' | 'dark') => void;
}

export const useUIStore = create<UIState>()(
  persist(
    (set) => ({
      sidebarCollapsed: false,
      chatSidebarCollapsed: false,
      mobileSidebarOpen: false,
      theme: 'light',
      modals: {},
      
      toggleSidebar: () => {
        set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed }));
      },
      
      setSidebarCollapsed: (collapsed) => {
        set({ sidebarCollapsed: collapsed });
      },
      
      toggleChatSidebar: () => {
        set((state) => ({ chatSidebarCollapsed: !state.chatSidebarCollapsed }));
      },
      
      setChatSidebarCollapsed: (collapsed) => {
        set({ chatSidebarCollapsed: collapsed });
      },
      
      openMobileSidebar: () => {
        set({ mobileSidebarOpen: true });
      },
      
      closeMobileSidebar: () => {
        set({ mobileSidebarOpen: false });
      },
      
      toggleMobileSidebar: () => {
        set((state) => ({ mobileSidebarOpen: !state.mobileSidebarOpen }));
      },
      
      openModal: (name) => {
        set((state) => ({ modals: { ...state.modals, [name]: true } }));
      },
      
      closeModal: (name) => {
        set((state) => ({ modals: { ...state.modals, [name]: false } }));
      },
      
      toggleModal: (name) => {
        set((state) => ({ modals: { ...state.modals, [name]: !state.modals[name] } }));
      },
      
      setTheme: (theme) => {
        set({ theme });
      },
    }),
    {
      name: 'sbt-ui-storage',
      partialize: (state) => ({
        sidebarCollapsed: state.sidebarCollapsed,
        chatSidebarCollapsed: state.chatSidebarCollapsed,
        theme: state.theme,
      }),
    }
  )
);
