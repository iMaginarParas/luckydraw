# DogtyDraw Mobile App

React Native + Expo mobile application for DogtyDraw raffle platform.

## 🚀 Features

### Customer App
- **Discover Events**: Browse all active events from approved businesses
- **Join Events**: Request to join events and view membership status
- **My Businesses**: View businesses you've joined
- **My Events**: Track events you're participating in

### Business App
- **Dashboard**: View event statistics and recent events
- **Profile**: View business information and approval status

### Admin App
- **Dashboard**: View platform statistics
- **Full admin features**: Available on web version

## 📱 Tech Stack

- **Framework**: React Native with Expo SDK
- **Navigation**: React Navigation (Stack + Bottom Tabs)
- **State Management**: React Context API
- **HTTP Client**: Axios with interceptors
- **Storage**: AsyncStorage for token persistence
- **UI**: Custom components with React Native StyleSheet

## 🛠️ Setup & Installation

### Prerequisites
- Node.js 18+
- Expo CLI
- iOS Simulator (Mac only) or Android Emulator

### Install Dependencies
```bash
cd /app/mobile
yarn install
```

### Environment Configuration
Update `.env` file with your backend URL:
```
EXPO_PUBLIC_API_URL=https://your-backend-url.com/api
```

### Run the App

**iOS (Mac only):**
```bash
yarn ios
```

**Android:**
```bash
yarn android
```

**Expo Go (Recommended for testing):**
```bash
yarn start
```
Then scan the QR code with Expo Go app on your phone.

**Web (for testing):**
```bash
yarn web
```

## 📂 Project Structure

```
/app/mobile/
├── App.js                          # Root component
├── app.json                        # Expo configuration
├── src/
│   ├── constants/
│   │   └── config.js              # App configuration & colors
│   ├── services/
│   │   ├── api.js                 # Axios instance with interceptors
│   │   └── auth.js                # Authentication service
│   ├── utils/
│   │   └── AuthContext.js         # Authentication context provider
│   ├── navigation/
│   │   └── AppNavigator.js        # Navigation configuration
│   └── screens/
│       ├── auth/
│       │   ├── LoginScreen.js     # Login for all roles
│       │   └── RegisterScreen.js  # Registration for customer/business
│       ├── customer/
│       │   ├── CustomerEventsScreen.js      # Browse events
│       │   ├── JoinedBusinessesScreen.js    # Joined businesses
│       │   └── JoinedEventsScreen.js        # Joined events
│       ├── business/
│       │   ├── BusinessDashboardScreen.js   # Business dashboard
│       │   └── BusinessProfileScreen.js     # Business profile
│       └── admin/
│           └── AdminDashboardScreen.js      # Admin dashboard
```

## 🔐 Authentication

The app supports 3 user roles:
- **Customer**: Can browse and join events
- **Business**: Can manage events and view statistics
- **Admin**: Can manage the platform

Authentication uses JWT tokens stored in AsyncStorage.

## 🌐 API Integration

Backend URL: Configured via `EXPO_PUBLIC_API_URL` environment variable

**Key Endpoints Used:**
- `POST /api/auth/login` - User login
- `POST /api/auth/customer/register` - Customer registration
- `POST /api/auth/business/register` - Business registration
- `GET /api/events/active` - Get active events (with membership status)
- `POST /api/events/join` - Join an event
- `GET /api/customers/my-businesses` - Get joined businesses
- `GET /api/customers/my-events` - Get joined events
- `GET /api/events/my` - Get business events
- `GET /api/auth/me` - Get current user profile

## 🎨 Design

- **Color Scheme**: Brown/tan theme matching web app
- **Primary Color**: #8B4513 (Saddle Brown)
- **Layout**: Bottom tab navigation for role-specific screens
- **Components**: Native React Native components with custom styling

## 📱 Features Implemented

### ✅ Core Features
- Multi-role authentication (Customer, Business, Admin)
- Event discovery and browsing
- Event joining with status tracking
- Business membership management
- Profile viewing
- Pull-to-refresh on all lists
- Loading states and error handling
- Token-based authentication with auto-logout on 401

### 🎯 Event Features
- View all active events
- Filter by business (backend support)
- Membership status display (not_joined, pending, approved)
- 1-day grace period for event expiration
- Event details (name, description, dates, coupon value)

## 🧪 Testing

### Test on Device
1. Install Expo Go app on your phone
2. Run `yarn start` in terminal
3. Scan QR code with Expo Go (Android) or Camera app (iOS)

### Test Credentials
- **Customer**: Create via registration or use test account
- **Business**: `biztest_1771350637@test.com / TestPass123!`
- **Admin**: `admin@dogtydraw.com / ThisIsAC0mplex&SecureP@sswordF0rDogtyDraw!`

## 📦 Building for Production

### Android APK
```bash
expo build:android
```

### iOS IPA
```bash
expo build:ios
```

### Using EAS Build (Recommended)
```bash
npm install -g eas-cli
eas build --platform android
eas build --platform ios
```

## 🔄 Synchronization with Web

The mobile app shares the same backend with the web application:
- Users can login with same credentials on mobile and web
- Data syncs automatically (events, memberships, profiles)
- Real-time updates via pull-to-refresh

## 🚧 Known Limitations

- QR code scanning not yet implemented (web feature)
- Receipt image upload not yet implemented
- Event creation/editing only on web (business users)
- Full admin features only on web
- No push notifications yet
- No offline mode

## 🔮 Future Enhancements

- Camera integration for receipt uploads
- QR code scanning for event joining
- Push notifications for event updates
- Offline mode with data caching
- Event creation/editing for business users
- Full admin management features
- Biometric authentication (Face ID, Touch ID)
- Social sharing features
- In-app messaging

## 📄 License

Part of the DogtyDraw platform.

## 🆘 Support

For issues or questions, contact the development team.
