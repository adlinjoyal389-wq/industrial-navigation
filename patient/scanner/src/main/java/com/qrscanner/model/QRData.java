package com.qrscanner.model;

public class QRData {
    private String content;
    private String timestamp;
    private String type;
    
    // Constructors
    public QRData() {}
    
    public QRData(String content, String timestamp, String type) {
        this.content = content;
        this.timestamp = timestamp;
        this.type = type;
    }
    
    // Getters and Setters
    public String getContent() {
        return content;
    }
    
    public void setContent(String content) {
        this.content = content;
    }
    
    public String getTimestamp() {
        return timestamp;
    }
    
    public void setTimestamp(String timestamp) {
        this.timestamp = timestamp;
    }
    
    public String getType() {
        return type;
    }
    
    public void setType(String type) {
        this.type = type;
    }
    
    @Override
    public String toString() {
        return "QRData{" +
                "content='" + content + '\'' +
                ", timestamp='" + timestamp + '\'' +
                ", type='" + type + '\'' +
                '}';
    }
}