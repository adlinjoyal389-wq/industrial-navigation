package com.qrscanner.servlet;

import com.qrscanner.model.QRData;
import com.google.gson.Gson;
import java.io.IOException;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;
import javax.servlet.ServletException;
import javax.servlet.annotation.WebServlet;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

@WebServlet("/QRCodeServlet")
public class QRCodeServlet extends HttpServlet {
    
    private List<QRData> scannedDataList = new ArrayList<>();
    private Gson gson = new Gson();
    
    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response) 
            throws ServletException, IOException {
        
        // Set response type
        response.setContentType("application/json");
        PrintWriter out = response.getWriter();
        
        try {
            // Get QR data from request
            String qrData = request.getParameter("qrData");
            
            if (qrData != null && !qrData.isEmpty()) {
                // Create QR data object
                QRData data = new QRData();
                data.setContent(qrData);
                data.setTimestamp(new java.util.Date().toString());
                data.setType(detectDataType(qrData));
                
                // Add to list (you might want to store in database)
                scannedDataList.add(data);
                
                // Prepare response
                String jsonResponse = gson.toJson(new ApiResponse("success", "Data received", data));
                out.print(jsonResponse);
            } else {
                String jsonResponse = gson.toJson(new ApiResponse("error", "No data received", null));
                out.print(jsonResponse);
            }
            
        } catch (Exception e) {
            e.printStackTrace();
            String jsonResponse = gson.toJson(new ApiResponse("error", e.getMessage(), null));
            out.print(jsonResponse);
        }
    }
    
    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response) 
            throws ServletException, IOException {
        
        response.setContentType("application/json");
        PrintWriter out = response.getWriter();
        
        // Return all scanned data
        String jsonResponse = gson.toJson(scannedDataList);
        out.print(jsonResponse);
    }
    
    private String detectDataType(String data) {
        if (data.startsWith("http://") || data.startsWith("https://")) {
            return "URL";
        } else if (data.matches("^[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,6}$")) {
            return "EMAIL";
        } else if (data.matches("^\\+?[0-9]{10,14}$")) {
            return "PHONE";
        } else {
            return "TEXT";
        }
    }
    
    // Inner class for API response
    class ApiResponse {
        String status;
        String message;
        QRData data;
        
        public ApiResponse(String status, String message, QRData data) {
            this.status = status;
            this.message = message;
            this.data = data;
        }
    }
}