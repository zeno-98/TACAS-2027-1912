pragma circom 2.2.2;

template TwoColumnComponent() {
    signal input alpha;
    signal input beta; 
    signal input X[2][2];  
    signal output out;
    out <== alpha + beta + X[0][0] + X[0][1] + X[1][0] + X[1][1];
}

template MinimalBug() {
    signal input data[4][2];
    
    signal output out;

    component comp1 = TwoColumnComponent();
    component comp2 = TwoColumnComponent();
    
    // Assertion failure occurs due to this ordering of scalar signals
    comp1.alpha <== 1;
    comp1.beta <== 2;
    comp2.alpha <== 3;
    comp2.beta <== 4;
    
    var cursor1 = 0;
    var cursor2 = 0;
    
    for (var i = 0; i < 4; i++) {
        if (i < 2) {
            comp1.X[cursor1][0] <== data[i][0];
            comp1.X[cursor1][1] <== data[i][1];
            cursor1++;
        } else {
            comp2.X[cursor2][0] <== data[i][0];
            comp2.X[cursor2][1] <== data[i][1];
            cursor2++;
        }
    }
    
    out <== comp1.out + comp2.out;
}

component main = MinimalBug(); 
