import React, { useState, useEffect } from 'react';
import {
  AppBar,
  Box,
  CssBaseline,
  Drawer,
  IconButton,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Typography,
  useTheme,
  useMediaQuery,
  Avatar,
  Menu,
  Button,
  Alert,
  Collapse,
  Divider,
} from '@mui/material';
import {
  Menu as MenuIcon,
  ChevronLeft as ChevronLeftIcon,
  Dashboard as DashboardIcon,
  Analytics as AnalyticsIcon,
  AccountCircle as AccountIcon,
  MonitorOutlined as MonitorOutlinedIcon,
  ExpandLess as ExpandLessIcon,
  ExpandMore as ExpandMoreIcon,
  People as PeopleIcon,
} from '@mui/icons-material';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import AccountCircleIcon from "@mui/icons-material/AccountCircle";
import BadgeIcon from "@mui/icons-material/Badge";
import logo from '../img/mrok.jpg';


const drawerWidth = 240;

interface LayoutProps {
  children: React.ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  const [mobileOpen, setMobileOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const navigate = useNavigate();
  const location = useLocation();
  const { user, userRole, logout, showTimeoutAlert, setShowTimeoutAlert } = useAuth();


useEffect(() => {
  const handler = () => {
    // Only show timeout alert if user is authenticated and has a token
    const hasToken = sessionStorage.getItem('auth_token');
    const authMethod = sessionStorage.getItem('auth_method');
    if (hasToken && authMethod) {
      setShowTimeoutAlert(true);
    }
  };

  globalThis.addEventListener('auth-expired', handler);
  return () => globalThis.removeEventListener('auth-expired', handler);
}, [setShowTimeoutAlert]);

const isAdmin = userRole?.toLowerCase() === 'admin';

  const handleDrawerToggle = () => {
    setMobileOpen(!mobileOpen);
  };

  const handleSidebarToggle = () => {
    setSidebarOpen(!sidebarOpen);
  };

  const handleProfileMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleProfileMenuClose = () => {
    setAnchorEl(null);
  };

  const handleLogout = () => {
    handleProfileMenuClose();
    logout();
  };


  



  const menuItems = isAdmin ? [
    {
      text: 'Nasabah',
      icon: <PeopleIcon />,
      subItems: [
        {text: 'Dashboard', icon: <DashboardIcon />, path: '/dashboard' },
        { text: 'Analytics', icon: <AnalyticsIcon />, path: '/analytics' },
        { text: 'Case ID', icon: <MonitorOutlinedIcon />, path: '/caseid' },
      ],
  },
  {
    text: 'Karyawan',
    icon: <BadgeIcon />,
    subItems: [
      { text: 'Dashboard', icon: <DashboardIcon />, path: '/dashboard-pegawai' },
      { text: 'Analytics', icon: <AnalyticsIcon />, path: '/analytics-pegawai' },
      { text: 'Case ID', icon: <MonitorOutlinedIcon />, path: '/caseid-pegawai' },
    ],
  },
  {
    text: 'User',
    icon: <AccountCircleIcon />,
    path: '/user',
  },
] : [
      {
      text: 'Nasabah',
      icon: <PeopleIcon />,
      subItems: [
        {text: 'Dashboard', icon: <DashboardIcon />, path: '/dashboard' },
        { text: 'Analytics', icon: <AnalyticsIcon />, path: '/analytics' },
        { text: 'Case ID', icon: <MonitorOutlinedIcon />, path: '/caseid' },
      ],
    },
    {
    text: 'Karyawan',
    icon: <BadgeIcon />,
    subItems: [
      { text: 'Dashboard', icon: <DashboardIcon />, path: '/dashboard-pegawai' },
      { text: 'Analytics', icon: <AnalyticsIcon />, path: '/analytics-pegawai' },
      { text: 'Case ID', icon: <MonitorOutlinedIcon />, path: '/caseid-pegawai' },
    ],
  },

  ];

  const [openSubMenus, setOpenSubMenus] = useState<{ [key: string]: boolean }>({});

  const toggleSubMenu = (text: string) => {
    setOpenSubMenus((prev: { [key: string]: boolean }) => ({
      ...prev,
      [text]: !prev[text],
    }));
  };

  const drawer = (
    <Box>
      <Toolbar>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', width: '100%' }}>
          <img src={logo} alt="Logo" style={{ width: 100, height: 50 }}/>
        </Box>
      </Toolbar>
      <Divider />
      <List>
        {menuItems.map((item) => (
          <React.Fragment key={item.text}>
            <ListItem disablePadding>
              <ListItemButton
                selected={location.pathname === item.path}
                onClick={() => {
                  if (item.subItems) {
                    toggleSubMenu(item.text);
                  } else {
                    navigate(item.path);
                    if (isMobile) {
                      setMobileOpen(false);
                    }
                  }
                }}
              >
                <ListItemIcon>{item.icon}</ListItemIcon>
                <ListItemText primary={item.text} />
                {item.subItems && (
                  <>{openSubMenus[item.text] ? <ExpandLessIcon /> : <ExpandMoreIcon />}</>
                )}
              </ListItemButton>
            </ListItem>
            {item.subItems && (
              <Collapse in={openSubMenus[item.text]} timeout="auto" unmountOnExit>
                <List component="div" disablePadding>
                  {item.subItems.map((subItem) => (
                    <ListItem key={subItem.text} disablePadding sx={{ pl: 4 }}

                    >
                      <ListItemButton
                        selected={location.pathname === subItem.path}
                        onClick={() => {
                          navigate(subItem.path);
                          if (isMobile) {
                            setMobileOpen(false);
                          }
                        }}
                      >
                        <ListItemIcon>{subItem.icon}</ListItemIcon>
                        <ListItemText primary={subItem.text} />
                      </ListItemButton>
                    </ListItem>
                  ))}
                </List>
              </Collapse>
            )}
          </React.Fragment>
        ))}
      </List>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex' }}>
      <CssBaseline />
      <AppBar
        position="fixed"
        sx={{
          width: { md: sidebarOpen ? `calc(100% - ${drawerWidth}px)` : '100%' },
          ml: { md: sidebarOpen ? `${drawerWidth}px` : '0px' },
          backgroundColor: '#FA965A',
          transition: theme.transitions.create(['width', 'margin'], {
            easing: theme.transitions.easing.sharp,
            duration: theme.transitions.duration.leavingScreen,
          }),
        }}
      >
        <Toolbar>
          <IconButton
            color="inherit"
            aria-label="open drawer"
            edge="start"
            onClick={handleDrawerToggle}
            sx={{ mr: 2, display: { md: 'none' } }}
          >
            <MenuIcon />
          </IconButton>
          <IconButton
            color="inherit"
            aria-label="toggle sidebar"
            edge="start"
            onClick={handleSidebarToggle}
            sx={{ mr: 2, display: { xs: 'none', md: 'block' } }}
          >
            <ChevronLeftIcon
              sx={{
                transform: sidebarOpen ? 'rotate(0deg)' : 'rotate(180deg)',
                transition: theme.transitions.create('transform', {
                  duration: theme.transitions.duration.shortest,
                }),
              }}
            />
          </IconButton>
          <Typography variant="h6" noWrap component="div" sx={{ flexGrow: 1}}>
            Dashboard Fraud Detection System ( FDS )
          </Typography>

          {/* User Profile Section */}
          <Box sx={{ display: 'flex', alignItems: 'center' }}>
            <Typography variant="body1" sx={{ mr: 1, display: { xs: 'none', sm: 'block' } }}>
              {user?.name}
            </Typography>
            <IconButton
              size="large"
              aria-label="account of current user"
              aria-controls="primary-search-account-menu"
              aria-haspopup="true"
              onClick={handleProfileMenuOpen}
              color="inherit"
            >
              <Avatar src={user?.picture} alt={user?.name} sx={{ width: 32, height: 32 }}>
                {!user?.picture && <AccountIcon />}
              </Avatar>
            </IconButton>
          </Box>

          {/* Profile Menu */}
          <Menu
            id="primary-search-account-menu"
            anchorEl={anchorEl}
            anchorOrigin={{
              vertical: "top",
              horizontal: "right",
            }}
            keepMounted
            transformOrigin={{
              vertical: "top",
              horizontal: "right",
            }}
            open={Boolean(anchorEl)}
            onClose={handleProfileMenuClose}
            sx={{ mt: 1 }}
          >
            <Box sx={{ p: 2, textAlign: "left", minWidth: 220 }}>
              {/* Info User */}
              <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
                <AccountCircleIcon fontSize="small" color="action" />
                <Box>
                  <Typography variant="subtitle1" >
                    {user?.name}
                  </Typography>
                </Box>
              </Box>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
                <BadgeIcon fontSize="small" color="action" />
                <Box>
                  <Typography variant="subtitle1">
                    {userRole}
                  </Typography>
                </Box>
              </Box>

              {/* Tombol Logout */}
              <Button
                variant="contained"
                color="error"
                fullWidth
                sx={{ borderRadius: 2 }}
                onClick={handleLogout}
              >
                Keluar
              </Button>
            </Box>
          </Menu>
        </Toolbar>
      </AppBar>
      <Box
        component="nav"
        sx={{
          width: { md: sidebarOpen ? drawerWidth : 0 },
          flexShrink: { md: 0 },
          transition: theme.transitions.create('width', {
            easing: theme.transitions.easing.sharp,
            duration: theme.transitions.duration.leavingScreen,
          }),
        }}
        aria-label="mailbox folders"
      >
        <Drawer
          variant="temporary"
          open={mobileOpen}
          onClose={handleDrawerToggle}
          ModalProps={{
            keepMounted: true,
          }}
          sx={{
            display: { xs: 'block', md: 'none' },
            '& .MuiDrawer-paper': {
              boxSizing: 'border-box',
              width: drawerWidth,
            },
          }}
        >
          {drawer}
        </Drawer>
        <Drawer
          variant="permanent"
          sx={{
            display: { xs: 'none', md: 'block' },
            '& .MuiDrawer-paper': {
              boxSizing: 'border-box',
              width: sidebarOpen ? drawerWidth : 0,
              overflowX: 'hidden',
              transition: theme.transitions.create('width', {
                easing: theme.transitions.easing.sharp,
                duration: theme.transitions.duration.leavingScreen,
              }),
            },
          }}
          open={sidebarOpen}
        >
          {drawer}
        </Drawer>
      </Box>
      <Box
        component="main"
        sx={{
          flexGrow: 1,
          p: 3,
          width: { md: sidebarOpen ? `calc(100% - ${drawerWidth}px)` : '100%' },
          transition: theme.transitions.create('width', {
            easing: theme.transitions.easing.sharp,
            duration: theme.transitions.duration.leavingScreen,
          }),
        }}
      >
        <Toolbar />
        {showTimeoutAlert && (
          <Alert 
            severity="warning" 
            sx={{ mb: 2 }}
            action={
               <Button 
                 color="inherit" 
                 size="small" 
                 onClick={logout}
               >
                Login
              </Button>
            }
          >
            Sesi Anda telah kedaluwarsa (lebih dari 1 jam). Silakan login kembali.
          </Alert>
        )}
        {children}
      </Box>
    </Box>
  );
};

export default Layout;

