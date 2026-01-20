import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";
import { getFirestore } from "firebase/firestore";
import { getStorage } from "firebase/storage";

const firebaseConfig = {
  apiKey: "AIzaSyCkZdcvOte2pYaes6vGvoqpAEQh988_S6E",
  authDomain: "stockmanagement-2a18b.firebaseapp.com",
  databaseURL: "https://stockmanagement-2a18b-default-rtdb.firebaseio.com",
  projectId: "stockmanagement-2a18b",
  storageBucket: "stockmanagement-2a18b.firebasestorage.app",
  messagingSenderId: "549712717589",
  appId: "1:549712717589:web:b0929c8e32f39ea212eb1c",
  measurementId: "G-ZYM85K421W"
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const firestore = getFirestore(app);
export const storage = getStorage(app);

export default app;
